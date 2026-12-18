"""Rice brand-product lookup and field calculator for PlantCare AI.

Reads the v1.2 rice_product_database.json schema. Manufacturer dose ranges
are presented as ranges; pack-cost optimisation uses the maximum listed dose
so the estimate does not under-purchase. Online seller prices are indicative,
not verified MRP/local quotations.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "data" / "rice_product_database.json"
ACRES_PER_HECTARE = 2.47105381


class RiceProductEngine:
    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = Path(database_path)
        self.database = self._load_database()

    def _load_database(self):
        if not self.database_path.exists():
            raise FileNotFoundError(
                f"Rice product database not found: {self.database_path}"
            )
        with self.database_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict) or not isinstance(data.get("pests"), dict):
            raise ValueError("Invalid rice product database structure.")
        if not isinstance(data.get("brand_specific_products", []), list):
            raise ValueError("brand_specific_products must be a list.")
        return data

    @staticmethod
    def _normalise(value):
        return " ".join(str(value or "").replace("_", " ").split()).casefold()

    @staticmethod
    def _area_in_acres(field_area, area_unit):
        try:
            area = float(field_area)
        except (TypeError, ValueError):
            raise ValueError("Field area must be a number.")
        if area <= 0:
            raise ValueError("Field area must be greater than zero.")
        if area_unit == "acre":
            return area
        if area_unit == "hectare":
            return area * ACRES_PER_HECTARE
        raise ValueError("Area unit must be 'acre' or 'hectare'.")

    def get_pest_record(self, pest_name):
        wanted = self._normalise(pest_name)
        for name, record in self.database["pests"].items():
            if self._normalise(name) == wanted:
                return record
        return None

    def get_products(self, pest_name):
        """Legacy generic product lookup retained for existing callers."""
        record = self.get_pest_record(pest_name)
        if not record:
            return {
                "found": False, "pest": pest_name, "products": [],
                "message": "No rice product record is available for this pest.",
            }
        return {
            "found": True,
            "pest": pest_name,
            "products": record.get("products", []),
            "estimated_cost": record.get("estimated_cost", {}),
            "calculator": record.get("calculator", {}),
        }

    def get_brand_products(self, pest_name):
        """Return only brand records explicitly mapped to the selected pest."""
        wanted = self._normalise(pest_name)
        matches = []
        for product in self.database.get("brand_specific_products", []):
            targets = product.get("target_pests", [])
            if any(self._normalise(target) == wanted for target in targets):
                dose = product.get("label_dose", {})
                packs = product.get("pack_options", [])
                matches.append({
                    "product_id": product.get("product_id"),
                    "brand_name": product.get("brand_name"),
                    "manufacturer": product.get("manufacturer"),
                    "active_ingredient": product.get("active_ingredient"),
                    "formulation": product.get("formulation"),
                    "target_pests": targets,
                    "dose_min": dose.get("value_min"),
                    "dose_max": dose.get("value_max"),
                    "dose_unit": dose.get("unit"),
                    "dose_status": dose.get("status"),
                    "dose_source": dose.get("source_url"),
                    "pack_options": packs,
                    "calculator_status": product.get("calculator_status"),
                    "manufacturer_verification": product.get("manufacturer_verification", {}),
                    "safety_note": product.get("safety_note"),
                })
        return {
            "found": bool(matches),
            "pest": pest_name,
            "products": matches,
            "message": None if matches else "No brand-specific products are mapped to this rice pest yet.",
        }

    @staticmethod
    def _best_pack_combination(required_quantity, pack_options, unit):
        """Find least-cost integer pack combination meeting required quantity."""
        valid = []
        for pack in pack_options:
            size = pack.get("pack_size")
            price = pack.get("price_inr")
            if (isinstance(size, (int, float)) and size > 0
                    and isinstance(price, (int, float)) and price >= 0
                    and pack.get("pack_unit") == unit):
                valid.append(pack)
        if not valid:
            return None

        # Dynamic programming by a 0.001-unit quantity grid. This keeps pack
        # counts integral and finds a least-cost combination without guessing.
        scale = 1000
        target = int(round(required_quantity * scale))
        max_pack = max(int(round(p["pack_size"] * scale)) for p in valid)
        limit = target + max_pack
        dp = [None] * (limit + 1)
        dp[0] = (0.0, [])
        for qty in range(limit + 1):
            if dp[qty] is None:
                continue
            cost, counts = dp[qty]
            for idx, pack in enumerate(valid):
                pack_qty = int(round(pack["pack_size"] * scale))
                new_qty = qty + pack_qty
                if new_qty > limit:
                    continue
                new_cost = cost + float(pack["price_inr"])
                new_counts = counts.copy()
                if len(new_counts) < len(valid):
                    new_counts.extend([0] * (len(valid) - len(new_counts)))
                new_counts[idx] += 1
                old = dp[new_qty]
                if old is None or new_cost < old[0]:
                    dp[new_qty] = (new_cost, new_counts)

        candidates = []
        for qty in range(target, limit + 1):
            if dp[qty] is not None:
                cost, counts = dp[qty]
                candidates.append((cost, qty - target, qty, counts))
        if not candidates:
            return None
        cost, surplus, purchased, counts = min(candidates, key=lambda x: (x[0], x[1]))
        selected = []
        for idx, count in enumerate(counts):
            if count:
                p = valid[idx]
                selected.append({
                    "pack_size": p["pack_size"],
                    "pack_unit": unit,
                    "quantity": count,
                    "unit_price_inr": p["price_inr"],
                    "line_total_inr": round(count * p["price_inr"], 2),
                    "seller": p.get("seller"),
                    "price_url": p.get("price_url"),
                    "price_checked_on": p.get("checked_on"),
                })
        return {
            "packs": selected,
            "total_cost_inr": round(cost, 2),
            "purchased_quantity": round(purchased / scale, 3),
            "unused_quantity": round(surplus / scale, 3),
            "quantity_unit": unit,
            "price_basis": "indicative_online_seller_listing",
        }

    def calculate_brand(self, pest_name, product_id, field_area,
                        area_unit="acre", dose_choice="maximum"):
        """Calculate a brand's manufacturer dose range and indicative pack cost.

        dose_choice is 'minimum' or 'maximum'. Maximum is the default for pack
        planning; follow the current product container label and local advice.
        """
        if dose_choice not in {"minimum", "maximum"}:
            raise ValueError("dose_choice must be 'minimum' or 'maximum'.")
        acres = self._area_in_acres(field_area, area_unit)
        brand = next((p for p in self.database.get("brand_specific_products", [])
                      if p.get("product_id") == product_id), None)
        if not brand:
            raise ValueError("Selected brand product was not found.")
        pest_match = self._normalise(pest_name)
        if not any(self._normalise(p) == pest_match for p in brand.get("target_pests", [])):
            raise ValueError("This brand is not mapped to the selected pest in the database.")

        dose = brand.get("label_dose", {})
        low, high = dose.get("value_min"), dose.get("value_max")
        dose_unit_text = dose.get("unit") or ""
        unit = dose_unit_text.split("/")[0].strip()
        dose_basis_text = dose_unit_text.split("/")[1].strip() if "/" in dose_unit_text else "acre"
        base = {
            "product_id": product_id,
            "brand_name": brand.get("brand_name"),
            "manufacturer": brand.get("manufacturer"),
            "active_ingredient": brand.get("active_ingredient"),
            "formulation": brand.get("formulation"),
            "field_area": float(field_area),
            "area_unit": area_unit,
            "area_in_acres": round(acres, 4),
            "dose_status": dose.get("status"),
            "dose_source": dose.get("source_url") or brand.get("manufacturer_verification", {}).get("source_url"),
            "safety_note": brand.get("safety_note"),
        }
        if not (isinstance(low, (int, float)) and isinstance(high, (int, float))
                and low > 0 and high >= low and unit and dose_basis_text == "acre"):

            return {
                **base,
                "calculation_available": False,
                "message": "A brand-specific manufacturer dose has not been confirmed. Quantity and cost calculation are disabled.",
            }

        min_qty = low * acres
        max_qty = high * acres
        chosen_qty = min_qty if dose_choice == "minimum" else max_qty
        pack_plan = self._best_pack_combination(
            chosen_qty, brand.get("pack_options", []), unit
        )
        price_status = "indicative_online_price_available" if pack_plan else "price_pending_for_this_brand"
        return {
            **base,
            "calculation_available": True,
            "dose_range": {"minimum": low, "maximum": high, "unit": f"{unit}/acre"},
            "required_quantity_range": {
                "minimum": round(min_qty, 3),
                "maximum": round(max_qty, 3),
                "unit": unit,
            },
            "dose_choice_for_pack_estimate": dose_choice,
            "quantity_for_pack_estimate": round(chosen_qty, 3),
            "quantity_unit": unit,
            "pack_plan": pack_plan,
            "estimated_cost_inr": pack_plan["total_cost_inr"] if pack_plan else None,
            "cost_status": price_status,
            "calculator_status": brand.get("calculator_status"),
            "price_disclaimer": "Online seller prices are indicative snapshots, not MRP or a guaranteed local price. Confirm price and current label before purchase/application.",
        }

    # Backwards-compatible generic calculation method retained for old callers.
    def calculate(self, pest_name, field_area, area_unit="acre", product_index=0):
        result = self.get_products(pest_name)
        if not result["found"]:
            return {**result, "calculation_available": False}
        products = result["products"]
        if not isinstance(products, list) or not products:
            return {**result, "calculation_available": False,
                    "message": "No generic verified products are available."}
        if not isinstance(product_index, int) or not 0 <= product_index < len(products):
            raise ValueError("Selected product index is invalid.")
        product = products[product_index]
        if product.get("verification_status") != "verified":
            return {**result, "calculation_available": False,
                    "message": "This generic product's label details are not verified."}
        # Legacy generic product calculation format.
        area = self._area_in_acres(field_area, area_unit)
        dose = product.get("dose_value")
        basis = product.get("dose_basis")
        unit = product.get("dose_unit")
        if not isinstance(dose, (int, float)) or dose <= 0 or basis not in {"per_acre", "per_hectare"} or not unit:
            return {**result, "calculation_available": False,
                    "message": "A verified label dose and dose basis are required."}
        treated_area = area if basis == "per_acre" else area / ACRES_PER_HECTARE
        quantity = dose * treated_area
        return {**result, "calculation_available": True, "calculation": {
            "product_name": product.get("product_name", "Selected product"),
            "field_area_acres": round(area, 4),
            "required_quantity": round(quantity, 4),
            "quantity_unit": unit,
            "label_source": product.get("label_source"),
            "estimated_cost_inr": None,
            "cost_status": "pending_price_verification",
        }}


if __name__ == "__main__":
    engine = RiceProductEngine()
    print("Rice Product Engine loaded.")
    print("Pest records:", len(engine.database["pests"]))
    print("Brand-specific products:", len(engine.database.get("brand_specific_products", [])))
    for pest in engine.database["pests"]:
        result = engine.get_brand_products(pest)
        print(f"- {pest}: {len(result['products'])} brand-specific product(s)")

