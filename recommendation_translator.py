"""Conservative phrase-based translations for PlantCare AI recommendations.

The English JSON files remain the source of truth. This module translates a
copy of recommendation content for display/storage in the current prediction.
Scientific names, product/brand names, active ingredients, URLs, source names,
formulations, and numeric values are deliberately preserved.

Unmapped sentences fall back to their original English wording; this avoids
inventing agricultural advice or mistranslating technical instructions.
"""

from copy import deepcopy

# Exact phrase translations. Technical names and pesticide label wording are
# intentionally not altered. Add reviewed phrases here as coverage expands.
PHRASES = {'kn': {'Fungal disease': 'ಶಿಲೀಂಧ್ರ ರೋಗ',
        'Bacterial disease': 'ಬ್ಯಾಕ್ಟೀರಿಯಾ ರೋಗ',
        'Viral disease': 'ವೈರಸ್ ರೋಗ',
        'Oomycete disease': 'ಊಮೈಸೀಟ್ ರೋಗ',
        'Healthy / no disease detected': 'ಆರೋಗ್ಯಕರ / ಯಾವುದೇ ರೋಗ ಪತ್ತೆಯಾಗಿಲ್ಲ',
        'No disease indicated by classifier': 'ವರ್ಗೀಕರಣ ಮಾದರಿಯಿಂದ ಯಾವುದೇ ರೋಗ ಸೂಚನೆಯಿಲ್ಲ',
        'No clear disease symptoms identified by the image classifier.': 'ಚಿತ್ರ ವರ್ಗೀಕರಣ ಮಾದರಿಯು ಸ್ಪಷ್ಟವಾದ '
                                                                         'ರೋಗ ಲಕ್ಷಣಗಳನ್ನು ಗುರುತಿಸಿಲ್ಲ.',
        'Continue routine monitoring': 'ನಿಯಮಿತ ಮೇಲ್ವಿಚಾರಣೆಯನ್ನು ಮುಂದುವರಿಸಿ.',
        'Continue orchard monitoring': 'ತೋಟದ ಮೇಲ್ವಿಚಾರಣೆಯನ್ನು ಮುಂದುವರಿಸಿ.',
        'Continue field scouting': 'ಹೊಲದ ನಿಯಮಿತ ಪರಿಶೀಲನೆಯನ್ನು ಮುಂದುವರಿಸಿ.',
        'Maintain balanced fertilizer application.': 'ಸಮತೋಲಿತ ರಸಗೊಬ್ಬರ ಬಳಕೆಯನ್ನು ಕಾಪಾಡಿಕೊಳ್ಳಿ.',
        'Use clean planting material': 'ರೋಗರಹಿತ ನೆಡುವ ವಸ್ತುಗಳನ್ನು ಬಳಸಿ.',
        'Use locally recommended resistant or tolerant rice varieties.': 'ಸ್ಥಳೀಯವಾಗಿ ಶಿಫಾರಸು ಮಾಡಿದ ರೋಗನಿರೋಧಕ '
                                                                         'ಅಥವಾ ಸಹಿಷ್ಣು ಭತ್ತದ ತಳಿಗಳನ್ನು ಬಳಸಿ.',
        'Avoid excessive nitrogen fertilizer application.': 'ಅತಿಯಾದ ನೈಟ್ರೋಜನ್ ರಸಗೊಬ್ಬರ ಬಳಕೆಯನ್ನು ತಪ್ಪಿಸಿ.',
        'Conserve beneficial insects and natural enemies.': 'ಉಪಯುಕ್ತ ಕೀಟಗಳು ಮತ್ತು ನೈಸರ್ಗಿಕ ಶತ್ರುಗಳನ್ನು '
                                                            'ಸಂರಕ್ಷಿಸಿ.',
        'Inspect representative plants and confirm the pest in the field.': 'ಪ್ರತಿನಿಧಿ ಸಸ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ '
                                                                            'ಮತ್ತು ಹೊಲದಲ್ಲಿ ಕೀಟದ ಗುರುತನ್ನು '
                                                                            'ದೃಢೀಕರಿಸಿ.',
        'Record crop stage, affected plants and visible damage.': 'ಬೆಳೆಯ ಹಂತ, ಬಾಧಿತ ಸಸ್ಯಗಳು ಮತ್ತು ಗೋಚರ '
                                                                  'ಹಾನಿಯನ್ನು ದಾಖಲಿಸಿ.',
        'Avoid pesticide application based only on the model prediction.': 'ಮಾದರಿಯ ಮುನ್ಸೂಚನೆಯ ಆಧಾರದ ಮೇಲೆ '
                                                                           'ಮಾತ್ರ ಕೀಟನಾಶಕವನ್ನು ಬಳಸಬೇಡಿ.',
        'Remove and destroy heavily infested plant parts or pest stages where practical and locally recommended.': 'ಸಾಧ್ಯವಾದಲ್ಲಿ '
                                                                                                                   'ಮತ್ತು '
                                                                                                                   'ಸ್ಥಳೀಯವಾಗಿ '
                                                                                                                   'ಶಿಫಾರಸು '
                                                                                                                   'ಮಾಡಿದರೆ, '
                                                                                                                   'ತೀವ್ರವಾಗಿ '
                                                                                                                   'ಬಾಧಿತ '
                                                                                                                   'ಸಸ್ಯ '
                                                                                                                   'ಭಾಗಗಳು '
                                                                                                                   'ಅಥವಾ '
                                                                                                                   'ಕೀಟದ '
                                                                                                                   'ಹಂತಗಳನ್ನು '
                                                                                                                   'ತೆಗೆದು '
                                                                                                                   'ನಾಶಮಾಡಿ.',
        'Repeat scouting and assess whether pest incidence and damage are increasing.': 'ಮತ್ತೆ ಹೊಲ ಪರಿಶೀಲನೆ '
                                                                                        'ಮಾಡಿ; ಕೀಟಗಳ ಪ್ರಮಾಣ '
                                                                                        'ಮತ್ತು ಹಾನಿ '
                                                                                        'ಹೆಚ್ಚುತ್ತಿದೆಯೇ ಎಂದು '
                                                                                        'ಅಂದಾಜಿಸಿ.',
        'Seek crop- and region-specific advice before treatment.': 'ಚಿಕಿತ್ಸೆಗೆ ಮೊದಲು ಬೆಳೆ ಮತ್ತು ಪ್ರದೇಶಕ್ಕೆ '
                                                                   'ಸಂಬಂಧಿಸಿದ ಸಲಹೆ ಪಡೆಯಿರಿ.',
        'Maintain field sanitation and crop rotation where recommended.': 'ಶಿಫಾರಸು ಮಾಡಿದಲ್ಲಿ ಹೊಲದ ಸ್ವಚ್ಛತೆ '
                                                                          'ಮತ್ತು ಬೆಳೆ ಪರಿವರ್ತನೆಯನ್ನು '
                                                                          'ಕಾಪಾಡಿಕೊಳ್ಳಿ.',
        'Conserve beneficial organisms and use integrated pest management.': 'ಉಪಯುಕ್ತ ಜೀವಿಗಳನ್ನು ಸಂರಕ್ಷಿಸಿ '
                                                                             'ಮತ್ತು ಸಮಗ್ರ ಕೀಟ ನಿರ್ವಹಣೆಯನ್ನು '
                                                                             'ಅನುಸರಿಸಿ.',
        'Review the season’s pest records to improve future monitoring.': 'ಮುಂದಿನ ಮೇಲ್ವಿಚಾರಣೆಯನ್ನು ಸುಧಾರಿಸಲು '
                                                                          'ಈ ಋತುವಿನ ಕೀಟ ದಾಖಲೆಗಳನ್ನು '
                                                                          'ಪರಿಶೀಲಿಸಿ.',
        'Initial inspection': 'ಆರಂಭಿಕ ಪರಿಶೀಲನೆ',
        'Follow-up inspection': 'ಮರುಪರಿಶೀಲನೆ',
        'After management': 'ನಿರ್ವಹಣೆಯ ನಂತರ',
        'Early crop stage': 'ಬೆಳೆಯ ಆರಂಭಿಕ ಹಂತ',
        'Active growth': 'ಸಕ್ರಿಯ ಬೆಳವಣಿಗೆಯ ಹಂತ',
        'Low observed incidence': 'ಕಡಿಮೆ ಪ್ರಮಾಣದ ಕೀಟ ಬಾಧೆ ಕಂಡುಬಂದಿದೆ',
        'Increasing incidence': 'ಕೀಟ ಬಾಧೆ ಹೆಚ್ಚುತ್ತಿದೆ',
        'Orange-yellow leaf spots; raised structures may occur underneath.': 'ಎಲೆಗಳ ಮೇಲೆ ಕಿತ್ತಳೆ-ಹಳದಿ ಕಲೆಗಳು '
                                                                             'ಕಾಣಿಸಬಹುದು; ಎಲೆಯ ಕೆಳಭಾಗದಲ್ಲಿ '
                                                                             'ಉಬ್ಬಿದ ರಚನೆಗಳು ಇರಬಹುದು.',
        'Confirm diagnosis': 'ರೋಗದ ಗುರುತನ್ನು ದೃಢೀಕರಿಸಿ.',
        'seek local advice about alternate juniper/cedar hosts.': 'ಪರ್ಯಾಯ ಜುನಿಪರ್/ಸೀಡರ್ ಆತಿಥೇಯ ಸಸ್ಯಗಳ ಬಗ್ಗೆ '
                                                                  'ಸ್ಥಳೀಯ ಸಲಹೆ ಪಡೆಯಿರಿ.',
        'Inspect new foliage after wet weather.': 'ಒದ್ದೆಯಾದ ಹವಾಮಾನದ ನಂತರ ಹೊಸ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.',
        'Choose locally suitable resistant cultivars': 'ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಗೆ ಸೂಕ್ತವಾದ ರೋಗನಿರೋಧಕ ತಳಿಗಳನ್ನು '
                                                       'ಆಯ್ಕೆಮಾಡಿ.',
        'monitor during wet spring weather.': 'ವಸಂತ ಋತುವಿನ ತೇವಾಂಶದ ಹವಾಮಾನದಲ್ಲಿ ಮೇಲ್ವಿಚಾರಣೆ ಮಾಡಿ.',
        'Treatment and Monitoring Schedule': 'ಚಿಕಿತ್ಸೆ ಮತ್ತು ಮೇಲ್ವಿಚಾರಣಾ ವೇಳಾಪಟ್ಟಿ',
        'Immediate action': 'ತಕ್ಷಣದ ಕ್ರಮ',
        'Initial assessment': 'ಆರಂಭಿಕ ಮೌಲ್ಯಮಾಪನ',
        'Follow-up monitoring': 'ಮುಂದುವರಿದ ಮೇಲ್ವಿಚಾರಣೆ',
        'Follow the timing stated in the database guidance': 'ಡೇಟಾಬೇಸ್ ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ ಸೂಚಿಸಿದ ಸಮಯವನ್ನು '
                                                             'ಅನುಸರಿಸಿ',
        'Ongoing prevention': 'ನಿರಂತರ ತಡೆಗಟ್ಟುವಿಕೆ',
        'Ongoing crop management': 'ನಿರಂತರ ಬೆಳೆ ನಿರ್ವಹಣೆ',
        'Never infer pesticide product, dose, mixing rate, spray interval, pre-harvest interval or re-entry interval from the classifier. Follow current local registration and product label, and consult a qualified agricultural extension officer.': 'ವರ್ಗೀಕರಣ '
                                                                                                                                                                                                                                                         'ಮಾದರಿಯ '
                                                                                                                                                                                                                                                         'ಆಧಾರದ '
                                                                                                                                                                                                                                                         'ಮೇಲೆ '
                                                                                                                                                                                                                                                         'ಕೀಟನಾಶಕ '
                                                                                                                                                                                                                                                         'ಉತ್ಪನ್ನ, '
                                                                                                                                                                                                                                                         'ಪ್ರಮಾಣ, '
                                                                                                                                                                                                                                                         'ಮಿಶ್ರಣದ '
                                                                                                                                                                                                                                                         'ಪ್ರಮಾಣ, '
                                                                                                                                                                                                                                                         'ಸಿಂಪಡಣೆ '
                                                                                                                                                                                                                                                         'ಅವಧಿ, '
                                                                                                                                                                                                                                                         'ಕೊಯ್ಲಿಗೆ '
                                                                                                                                                                                                                                                         'ಮುನ್ನದ '
                                                                                                                                                                                                                                                         'ಕಾಯುವ '
                                                                                                                                                                                                                                                         'ಅವಧಿ '
                                                                                                                                                                                                                                                         'ಅಥವಾ '
                                                                                                                                                                                                                                                         'ಮರುಪ್ರವೇಶ '
                                                                                                                                                                                                                                                         'ಅವಧಿಯನ್ನು '
                                                                                                                                                                                                                                                         'ಊಹಿಸಬೇಡಿ. '
                                                                                                                                                                                                                                                         'ಪ್ರಸ್ತುತ '
                                                                                                                                                                                                                                                         'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                                         'ನೋಂದಣಿ '
                                                                                                                                                                                                                                                         'ಮತ್ತು '
                                                                                                                                                                                                                                                         'ಉತ್ಪನ್ನದ '
                                                                                                                                                                                                                                                         'ಲೇಬಲ್ '
                                                                                                                                                                                                                                                         'ಅನ್ನು '
                                                                                                                                                                                                                                                         'ಅನುಸರಿಸಿ; '
                                                                                                                                                                                                                                                         'ಅರ್ಹ '
                                                                                                                                                                                                                                                         'ಕೃಷಿ '
                                                                                                                                                                                                                                                         'ವಿಸ್ತರಣಾಧಿಕಾರಿಯನ್ನು '
                                                                                                                                                                                                                                                         'ಸಂಪರ್ಕಿಸಿ.',
        'Higher Model Score - Confirm Identification': 'ಹೆಚ್ಚಿನ ಮಾದರಿ ಅಂಕ – ಗುರುತಿಸುವಿಕೆಯನ್ನು ದೃಢೀಕರಿಸಿ',
        'The model gives a higher score to this disease prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'ಈ '
                                                                                                                                                                              'ರೋಗದ '
                                                                                                                                                                              'ಮುನ್ಸೂಚನೆಗೆ '
                                                                                                                                                                              'ಮಾದರಿ '
                                                                                                                                                                              'ಹೆಚ್ಚಿನ '
                                                                                                                                                                              'ಅಂಕ '
                                                                                                                                                                              'ನೀಡಿದೆ. '
                                                                                                                                                                              'ಆದರೂ '
                                                                                                                                                                              'ಇದು '
                                                                                                                                                                              'ಸರಿಯಾದ '
                                                                                                                                                                              'ಗುರುತಿಸುವಿಕೆಗೆ '
                                                                                                                                                                              'ಖಾತರಿಯಲ್ಲ. '
                                                                                                                                                                              'ಚಿಕಿತ್ಸೆಯನ್ನು '
                                                                                                                                                                              'ಆಯ್ಕೆಮಾಡುವ '
                                                                                                                                                                              'ಮೊದಲು '
                                                                                                                                                                              'ಫಲಿತಾಂಶವನ್ನು '
                                                                                                                                                                              'ದೃಢೀಕರಿಸಿ.',
        "This score is the model's softmax output. It is not a calibrated probability or a guarantee that the prediction is correct.": 'ಈ '
                                                                                                                                       'ಅಂಕವು '
                                                                                                                                       'ಮಾದರಿಯ '
                                                                                                                                       'softmax '
                                                                                                                                       'ಫಲಿತಾಂಶವಾಗಿದೆ. '
                                                                                                                                       'ಇದು '
                                                                                                                                       'ಮಾಪನಾಂಕಿತ '
                                                                                                                                       'ಸಂಭವನೀಯತೆ '
                                                                                                                                       'ಅಲ್ಲ '
                                                                                                                                       'ಮತ್ತು '
                                                                                                                                       'ಮುನ್ಸೂಚನೆ '
                                                                                                                                       'ಸರಿಯಾಗಿದೆ '
                                                                                                                                       'ಎಂಬ '
                                                                                                                                       'ಖಾತರಿಯೂ '
                                                                                                                                       'ಅಲ್ಲ.',
        'The AI model identified the following three highest-scoring pest classes from the uploaded image.': 'ಅಪ್\u200cಲೋಡ್ '
                                                                                                             'ಮಾಡಿದ '
                                                                                                             'ಚಿತ್ರದಿಂದ '
                                                                                                             'AI '
                                                                                                             'ಮಾದರಿಯು '
                                                                                                             'ಅತಿ '
                                                                                                             'ಹೆಚ್ಚು '
                                                                                                             'ಅಂಕ '
                                                                                                             'ಪಡೆದ '
                                                                                                             'ಮೂರು '
                                                                                                             'ಕೀಟ '
                                                                                                             'ವರ್ಗಗಳನ್ನು '
                                                                                                             'ಗುರುತಿಸಿದೆ.',
        "These scores represent the model's relative prediction outputs. They are not calibrated probabilities or guarantees of correct identification. Confirm the pest before selecting a treatment.": 'ಈ '
                                                                                                                                                                                                         'ಅಂಕಗಳು '
                                                                                                                                                                                                         'ಮಾದರಿಯ '
                                                                                                                                                                                                         'ಸಾಪೇಕ್ಷ '
                                                                                                                                                                                                         'ಮುನ್ಸೂಚನೆ '
                                                                                                                                                                                                         'ಫಲಿತಾಂಶಗಳನ್ನು '
                                                                                                                                                                                                         'ಸೂಚಿಸುತ್ತವೆ. '
                                                                                                                                                                                                         'ಇವು '
                                                                                                                                                                                                         'ಮಾಪನಾಂಕಿತ '
                                                                                                                                                                                                         'ಸಂಭವನೀಯತೆಗಳಲ್ಲ '
                                                                                                                                                                                                         'ಅಥವಾ '
                                                                                                                                                                                                         'ಗುರುತಿಸುವಿಕೆ '
                                                                                                                                                                                                         'ಸರಿಯಾಗಿದೆ '
                                                                                                                                                                                                         'ಎಂಬ '
                                                                                                                                                                                                         'ಖಾತರಿಯೂ '
                                                                                                                                                                                                         'ಅಲ್ಲ. '
                                                                                                                                                                                                         'ಚಿಕಿತ್ಸೆ '
                                                                                                                                                                                                         'ಆಯ್ಕೆಮಾಡುವ '
                                                                                                                                                                                                         'ಮೊದಲು '
                                                                                                                                                                                                         'ಕೀಟದ '
                                                                                                                                                                                                         'ಗುರುತನ್ನು '
                                                                                                                                                                                                         'ದೃಢೀಕರಿಸಿ.',
        'The model gives a higher score to this pest prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'ಈ '
                                                                                                                                                                           'ಕೀಟದ '
                                                                                                                                                                           'ಮುನ್ಸೂಚನೆಗೆ '
                                                                                                                                                                           'ಮಾದರಿಯು '
                                                                                                                                                                           'ಹೆಚ್ಚಿನ '
                                                                                                                                                                           'ಅಂಕ '
                                                                                                                                                                           'ನೀಡಿದೆ. '
                                                                                                                                                                           'ಆದರೂ '
                                                                                                                                                                           'ಇದು '
                                                                                                                                                                           'ಸರಿಯಾದ '
                                                                                                                                                                           'ಗುರುತಿಸುವಿಕೆಗೆ '
                                                                                                                                                                           'ಖಾತರಿಯಲ್ಲ. '
                                                                                                                                                                           'ಚಿಕಿತ್ಸೆ '
                                                                                                                                                                           'ಆಯ್ಕೆಮಾಡುವ '
                                                                                                                                                                           'ಮೊದಲು '
                                                                                                                                                                           'ಫಲಿತಾಂಶವನ್ನು '
                                                                                                                                                                           'ದೃಢೀಕರಿಸಿ.',
        'Verified management information is available for White Backed Plant Hopper on Rice.': 'ಭತ್ತದ '
                                                                                               'ಬೆಳೆಯಲ್ಲಿನ '
                                                                                               'White Backed '
                                                                                               'Plant Hopper '
                                                                                               'ಕೀಟದ '
                                                                                               'ನಿರ್ವಹಣೆಗೆ '
                                                                                               'ಪರಿಶೀಲಿತ '
                                                                                               'ಮಾಹಿತಿ '
                                                                                               'ಲಭ್ಯವಿದೆ.',
        'Nymphs and adults are generally found feeding near the base of rice tillers.': 'ಮರಿ ಕೀಟಗಳು ಮತ್ತು '
                                                                                        'ಪೂರ್ಣವಯಸ್ಕ ಕೀಟಗಳು '
                                                                                        'ಸಾಮಾನ್ಯವಾಗಿ ಭತ್ತದ '
                                                                                        'ಪೈರುಗಳ ಬುಡದ ಬಳಿ '
                                                                                        'ಆಹಾರ ಸೇವಿಸುತ್ತವೆ.',
        'The insects suck sap from rice plants, causing weakening and stunted growth.': 'ಈ ಕೀಟಗಳು ಭತ್ತದ '
                                                                                        'ಸಸ್ಯಗಳಿಂದ ರಸವನ್ನು '
                                                                                        'ಹೀರುತ್ತವೆ. ಇದರಿಂದ '
                                                                                        'ಸಸ್ಯಗಳು ದುರ್ಬಲವಾಗಿ '
                                                                                        'ಬೆಳವಣಿಗೆ '
                                                                                        'ಕುಂಠಿತವಾಗುತ್ತದೆ.',
        'Affected leaves may turn yellow and gradually dry from the tips.': 'ಬಾಧಿತ ಎಲೆಗಳು ಹಳದಿಯಾಗಿ, ತುದಿಯಿಂದ '
                                                                            'ಕ್ರಮೇಣ ಒಣಗಬಹುದು.',
        'Heavy infestation can produce hopper burn, with irregular patches of drying plants.': 'ತೀವ್ರ '
                                                                                               'ಕೀಟಬಾಧೆಯಿಂದ '
                                                                                               'ಸಸ್ಯಗಳು '
                                                                                               'ಅನಿಯಮಿತ '
                                                                                               'ಪ್ರದೇಶಗಳಲ್ಲಿ '
                                                                                               "ಒಣಗಿ 'ಹಾಪರ್ "
                                                                                               "ಬರ್ನ್' ಲಕ್ಷಣ "
                                                                                               'ಕಾಣಿಸಬಹುದು.',
        'Severe infestation may cause extensive crop damage and plant death.': 'ತೀವ್ರ ಕೀಟಬಾಧೆಯು ಬೆಳೆಗೆ '
                                                                               'ವ್ಯಾಪಕ ಹಾನಿ ಉಂಟುಮಾಡಿ ಸಸ್ಯಗಳ '
                                                                               'ಸಾವಿಗೂ ಕಾರಣವಾಗಬಹುದು.',
        'The insect can transmit certain rice viral diseases, including rice grassy stunt and rice ragged stunt-associated diseases.': 'ಈ '
                                                                                                                                       'ಕೀಟವು '
                                                                                                                                       'Rice '
                                                                                                                                       'grassy '
                                                                                                                                       'stunt '
                                                                                                                                       'ಮತ್ತು '
                                                                                                                                       'Rice '
                                                                                                                                       'ragged '
                                                                                                                                       'stunt '
                                                                                                                                       'ಸಂಬಂಧಿತ '
                                                                                                                                       'ರೋಗಗಳು '
                                                                                                                                       'ಸೇರಿದಂತೆ '
                                                                                                                                       'ಕೆಲವು '
                                                                                                                                       'ಭತ್ತದ '
                                                                                                                                       'ವೈರಸ್ '
                                                                                                                                       'ರೋಗಗಳನ್ನು '
                                                                                                                                       'ಹರಡಬಹುದು.',
        'White Backed Plant Hopper (Sogatella furcifera) is a sap-sucking pest of rice. Nymphs and adults feed near the base of tillers, causing stunted growth, yellowing and drying. Severe infestation may cause hopper burn and significant crop damage. It can also transmit rice viral diseases.': 'White '
                                                                                                                                                                                                                                                                                                         'Backed '
                                                                                                                                                                                                                                                                                                         'Plant '
                                                                                                                                                                                                                                                                                                         'Hopper '
                                                                                                                                                                                                                                                                                                         '(Sogatella '
                                                                                                                                                                                                                                                                                                         'furcifera) '
                                                                                                                                                                                                                                                                                                         'ಭತ್ತದ '
                                                                                                                                                                                                                                                                                                         'ರಸ '
                                                                                                                                                                                                                                                                                                         'ಹೀರುವ '
                                                                                                                                                                                                                                                                                                         'ಕೀಟವಾಗಿದೆ. '
                                                                                                                                                                                                                                                                                                         'ಇದರ '
                                                                                                                                                                                                                                                                                                         'ಮರಿ '
                                                                                                                                                                                                                                                                                                         'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                         'ಪೂರ್ಣವಯಸ್ಕ '
                                                                                                                                                                                                                                                                                                         'ಕೀಟಗಳು '
                                                                                                                                                                                                                                                                                                         'ಪೈರುಗಳ '
                                                                                                                                                                                                                                                                                                         'ಬುಡದ '
                                                                                                                                                                                                                                                                                                         'ಬಳಿ '
                                                                                                                                                                                                                                                                                                         'ಆಹಾರ '
                                                                                                                                                                                                                                                                                                         'ಸೇವಿಸಿ '
                                                                                                                                                                                                                                                                                                         'ಬೆಳವಣಿಗೆ '
                                                                                                                                                                                                                                                                                                         'ಕುಂಠಿತ, '
                                                                                                                                                                                                                                                                                                         'ಎಲೆ '
                                                                                                                                                                                                                                                                                                         'ಹಳದಿಯಾಗುವುದು '
                                                                                                                                                                                                                                                                                                         'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                         'ಒಣಗುವಿಕೆಗೆ '
                                                                                                                                                                                                                                                                                                         'ಕಾರಣವಾಗುತ್ತವೆ. '
                                                                                                                                                                                                                                                                                                         'ತೀವ್ರ '
                                                                                                                                                                                                                                                                                                         'ಬಾಧೆಯಿಂದ '
                                                                                                                                                                                                                                                                                                         'ಹಾಪರ್ '
                                                                                                                                                                                                                                                                                                         'ಬರ್ನ್ '
                                                                                                                                                                                                                                                                                                         'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                         'ಹೆಚ್ಚಿನ '
                                                                                                                                                                                                                                                                                                         'ಬೆಳೆ '
                                                                                                                                                                                                                                                                                                         'ಹಾನಿ '
                                                                                                                                                                                                                                                                                                         'ಉಂಟಾಗಬಹುದು. '
                                                                                                                                                                                                                                                                                                         'ಇದು '
                                                                                                                                                                                                                                                                                                         'ಭತ್ತದ '
                                                                                                                                                                                                                                                                                                         'ವೈರಸ್ '
                                                                                                                                                                                                                                                                                                         'ರೋಗಗಳನ್ನೂ '
                                                                                                                                                                                                                                                                                                         'ಹರಡಬಹುದು.',
        'Cultural': 'ಕೃಷಿ ಪದ್ಧತಿಗಳ ಮೂಲಕ ನಿರ್ವಹಣೆ',
        'Biological': 'ಜೈವಿಕ ನಿರ್ವಹಣೆ',
        'Organic': 'ಸಾವಯವ ನಿರ್ವಹಣೆ',
        'Chemical': 'ರಾಸಾಯನಿಕ ನಿರ್ವಹಣೆ',
        'Avoid excessive application of nitrogen fertilizers.': 'ನೈಟ್ರೋಜನ್ ರಸಗೊಬ್ಬರಗಳನ್ನು ಅತಿಯಾಗಿ '
                                                                'ಹಾಕುವುದನ್ನು ತಪ್ಪಿಸಿ.',
        'Apply nitrogen in balanced and split doses according to local recommendations.': 'ಸ್ಥಳೀಯ ಶಿಫಾರಸುಗಳ '
                                                                                          'ಪ್ರಕಾರ ನೈಟ್ರೋಜನ್ '
                                                                                          'ಅನ್ನು ಸಮತೋಲಿತವಾಗಿ '
                                                                                          'ಮತ್ತು ವಿಭಜಿತ '
                                                                                          'ಪ್ರಮಾಣಗಳಲ್ಲಿ '
                                                                                          'ಬಳಸಿ.',
        'Maintain suitable plant spacing and avoid excessively dense planting.': 'ಸಸ್ಯಗಳ ನಡುವೆ ಸೂಕ್ತ '
                                                                                 'ಅಂತರವನ್ನು ಕಾಪಾಡಿ ಮತ್ತು '
                                                                                 'ಅತಿಯಾದ ದಟ್ಟ ನಾಟಿ ತಪ್ಪಿಸಿ.',
        'Use intermittent drainage where suitable and recommended for the rice field.': 'ಭತ್ತದ ಹೊಲಕ್ಕೆ '
                                                                                        'ಸೂಕ್ತವಾಗಿದ್ದು '
                                                                                        'ಶಿಫಾರಸು ಮಾಡಿದಲ್ಲಿ '
                                                                                        'ಮಧ್ಯಂತರವಾಗಿ ನೀರು '
                                                                                        'ಹರಿಸುವ ವಿಧಾನ '
                                                                                        'ಅನುಸರಿಸಿ.',
        'Synchronize planting with neighbouring fields where feasible.': 'ಸಾಧ್ಯವಾದಲ್ಲಿ ನೆರೆಹೊರೆಯ ಹೊಲಗಳೊಂದಿಗೆ '
                                                                         'ನಾಟಿ ಸಮಯವನ್ನು ಸಮನ್ವಯಗೊಳಿಸಿ.',
        'Use locally recommended rice varieties with resistance or tolerance to WBPH.': 'WBPH ವಿರುದ್ಧ '
                                                                                        'ನಿರೋಧಕತೆ ಅಥವಾ '
                                                                                        'ಸಹಿಷ್ಣುತೆ ಹೊಂದಿರುವ '
                                                                                        'ಸ್ಥಳೀಯವಾಗಿ ಶಿಫಾರಸು '
                                                                                        'ಮಾಡಿದ ಭತ್ತದ '
                                                                                        'ತಳಿಗಳನ್ನು ಬಳಸಿ.',
        'Monitor hopper populations using suitable light traps and field inspections.': 'ಸೂಕ್ತ ಲೈಟ್ '
                                                                                        'ಟ್ರ್ಯಾಪ್\u200cಗಳು '
                                                                                        'ಮತ್ತು ಹೊಲ '
                                                                                        'ಪರಿಶೀಲನೆಗಳ ಮೂಲಕ '
                                                                                        'ಹಾಪರ್ ಕೀಟಗಳ '
                                                                                        'ಸಂಖ್ಯೆಯನ್ನು '
                                                                                        'ಮೇಲ್ವಿಚಾರಣೆ ಮಾಡಿ.',
        'Remove post-harvest rice stubble and avoid ratooning where recommended by local agricultural guidance.': 'ಸ್ಥಳೀಯ '
                                                                                                                  'ಕೃಷಿ '
                                                                                                                  'ಮಾರ್ಗದರ್ಶನ '
                                                                                                                  'ಶಿಫಾರಸು '
                                                                                                                  'ಮಾಡಿದಲ್ಲಿ '
                                                                                                                  'ಕೊಯ್ಲಿನ '
                                                                                                                  'ನಂತರ '
                                                                                                                  'ಭತ್ತದ '
                                                                                                                  'ಕೂಳೆಗಳನ್ನು '
                                                                                                                  'ತೆಗೆದುಹಾಕಿ '
                                                                                                                  'ಮತ್ತು '
                                                                                                                  'ರಾಟೂನ್ '
                                                                                                                  'ಬೆಳೆಯನ್ನು '
                                                                                                                  'ತಪ್ಪಿಸಿ.',
        'Conserve Cyrtorhinus lividipennis, an important natural predator of planthopper eggs and young stages.': 'ಪ್ಲಾಂಟ್\u200cಹಾಪರ್ '
                                                                                                                  'ಮೊಟ್ಟೆಗಳು '
                                                                                                                  'ಮತ್ತು '
                                                                                                                  'ಆರಂಭಿಕ '
                                                                                                                  'ಹಂತಗಳನ್ನು '
                                                                                                                  'ಬೇಟೆಯಾಡುವ '
                                                                                                                  'ಪ್ರಮುಖ '
                                                                                                                  'ನೈಸರ್ಗಿಕ '
                                                                                                                  'ಶತ್ರುವಾದ '
                                                                                                                  'Cyrtorhinus '
                                                                                                                  'lividipennis '
                                                                                                                  'ಅನ್ನು '
                                                                                                                  'ಸಂರಕ್ಷಿಸಿ.',
        'Conserve spiders, ladybird beetles, ground beetles and other beneficial predators.': 'ಜೇಡಗಳು, '
                                                                                              'ಲೇಡಿಬರ್ಡ್ '
                                                                                              'ಜೀರುಂಡೆಗಳು, '
                                                                                              'ನೆಲದ '
                                                                                              'ಜೀರುಂಡೆಗಳು '
                                                                                              'ಮತ್ತು ಇತರ '
                                                                                              'ಉಪಯುಕ್ತ '
                                                                                              'ಬೇಟೆಗಾರ '
                                                                                              'ಕೀಟಗಳನ್ನು '
                                                                                              'ಸಂರಕ್ಷಿಸಿ.',
        'Anagrus species are reported as egg parasitoids of planthoppers.': 'Anagrus ಪ್ರಭೇದಗಳು '
                                                                            'ಪ್ಲಾಂಟ್\u200cಹಾಪರ್\u200cಗಳ '
                                                                            'ಮೊಟ್ಟೆಗಳ ಪರಾವಲಂಬಿಗಳೆಂದು '
                                                                            'ವರದಿಯಾಗಿದೆ.',
        'Pachygonatopus species are reported as biological control agents of planthoppers.': 'Pachygonatopus '
                                                                                             'ಪ್ರಭೇದಗಳು '
                                                                                             'ಪ್ಲಾಂಟ್\u200cಹಾಪರ್\u200cಗಳ '
                                                                                             'ಜೈವಿಕ ನಿಯಂತ್ರಣ '
                                                                                             'ಜೀವಿಗಳೆಂದು '
                                                                                             'ವರದಿಯಾಗಿದೆ.',
        'Avoid unnecessary broad-spectrum insecticide applications that can destroy natural enemies.': 'ನೈಸರ್ಗಿಕ '
                                                                                                       'ಶತ್ರುಗಳನ್ನು '
                                                                                                       'ನಾಶಮಾಡಬಹುದಾದ '
                                                                                                       'ವ್ಯಾಪಕ '
                                                                                                       'ಪರಿಣಾಮದ '
                                                                                                       'ಕೀಟನಾಶಕಗಳನ್ನು '
                                                                                                       'ಅನಗತ್ಯವಾಗಿ '
                                                                                                       'ಬಳಸಬೇಡಿ.',
        'Monitor the balance between pest populations and natural enemy populations.': 'ಕೀಟಗಳ ಸಂಖ್ಯೆ ಮತ್ತು '
                                                                                       'ಅವುಗಳ ನೈಸರ್ಗಿಕ '
                                                                                       'ಶತ್ರುಗಳ ಸಂಖ್ಯೆಯ '
                                                                                       'ನಡುವಿನ ಸಮತೋಲನವನ್ನು '
                                                                                       'ಗಮನಿಸಿ.',
        'Neem-based botanical preparations may be considered under locally validated rice IPM guidance.': 'ಸ್ಥಳೀಯವಾಗಿ '
                                                                                                          'ಪರಿಶೀಲಿತ '
                                                                                                          'ಭತ್ತದ '
                                                                                                          'IPM '
                                                                                                          'ಮಾರ್ಗದರ್ಶನದಡಿ '
                                                                                                          'ಬೇವಿನ '
                                                                                                          'ಆಧಾರಿತ '
                                                                                                          'ಸಸ್ಯಸಾರ '
                                                                                                          'ತಯಾರಿಕೆಗಳನ್ನು '
                                                                                                          'ಪರಿಗಣಿಸಬಹುದು.',
        'Neem seed kernel extract (NSKE) is included in TNAU botanical management guidance for WBPH.': 'WBPH '
                                                                                                       'ನಿರ್ವಹಣೆಗೆ '
                                                                                                       'TNAU '
                                                                                                       'ಸಸ್ಯಾಧಾರಿತ '
                                                                                                       'ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ '
                                                                                                       'ಬೇವಿನ '
                                                                                                       'ಬೀಜದ '
                                                                                                       'ಕಾಳಿನ '
                                                                                                       'ಸಾರ '
                                                                                                       '(NSKE) '
                                                                                                       'ಅನ್ನು '
                                                                                                       'ಸೇರಿಸಲಾಗಿದೆ.',
        'Andrographis paniculata botanical preparations are mentioned in TNAU guidance.': 'TNAU '
                                                                                          'ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ '
                                                                                          'Andrographis '
                                                                                          'paniculata '
                                                                                          'ಸಸ್ಯಾಧಾರಿತ '
                                                                                          'ತಯಾರಿಕೆಗಳನ್ನು '
                                                                                          'ಉಲ್ಲೇಖಿಸಲಾಗಿದೆ.',
        'Garlic, ginger and chilli-based botanical extracts are also mentioned in TNAU guidance.': 'ಬೆಳ್ಳುಳ್ಳಿ, '
                                                                                                   'ಶುಂಠಿ '
                                                                                                   'ಮತ್ತು '
                                                                                                   'ಮೆಣಸಿನಕಾಯಿ '
                                                                                                   'ಆಧಾರಿತ '
                                                                                                   'ಸಸ್ಯಸಾರಗಳನ್ನೂ '
                                                                                                   'TNAU '
                                                                                                   'ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ '
                                                                                                   'ಉಲ್ಲೇಖಿಸಲಾಗಿದೆ.',
        'Use only correctly prepared and locally recommended botanical formulations.': 'ಸರಿಯಾಗಿ ತಯಾರಿಸಿದ '
                                                                                       'ಮತ್ತು ಸ್ಥಳೀಯವಾಗಿ '
                                                                                       'ಶಿಫಾರಸು ಮಾಡಿದ '
                                                                                       'ಸಸ್ಯಾಧಾರಿತ '
                                                                                       'ಮಿಶ್ರಣಗಳನ್ನು ಮಾತ್ರ '
                                                                                       'ಬಳಸಿ.',
        'Monitor pest populations after botanical management and consult local agricultural experts if infestation continues.': 'ಸಸ್ಯಾಧಾರಿತ '
                                                                                                                                'ನಿರ್ವಹಣೆಯ '
                                                                                                                                'ನಂತರ '
                                                                                                                                'ಕೀಟಗಳ '
                                                                                                                                'ಸಂಖ್ಯೆಯನ್ನು '
                                                                                                                                'ಗಮನಿಸಿ; '
                                                                                                                                'ಬಾಧೆ '
                                                                                                                                'ಮುಂದುವರಿದರೆ '
                                                                                                                                'ಸ್ಥಳೀಯ '
                                                                                                                                'ಕೃಷಿ '
                                                                                                                                'ತಜ್ಞರನ್ನು '
                                                                                                                                'ಸಂಪರ್ಕಿಸಿ.',
        'Consider chemical intervention only after confirming the pest and assessing field infestation.': 'ಕೀಟದ '
                                                                                                          'ಗುರುತನ್ನು '
                                                                                                          'ದೃಢೀಕರಿಸಿ '
                                                                                                          'ಹೊಲದಲ್ಲಿನ '
                                                                                                          'ಬಾಧೆಯ '
                                                                                                          'ಮಟ್ಟವನ್ನು '
                                                                                                          'ಅಂದಾಜಿಸಿದ '
                                                                                                          'ನಂತರ '
                                                                                                          'ಮಾತ್ರ '
                                                                                                          'ರಾಸಾಯನಿಕ '
                                                                                                          'ಕ್ರಮವನ್ನು '
                                                                                                          'ಪರಿಗಣಿಸಿ.',
        'Use the locally applicable economic threshold and consider the abundance of natural predators.': 'ಸ್ಥಳೀಯವಾಗಿ '
                                                                                                          'ಅನ್ವಯಿಸುವ '
                                                                                                          'ಆರ್ಥಿಕ '
                                                                                                          'ನಷ್ಟ '
                                                                                                          'ಮಿತಿಯನ್ನು '
                                                                                                          'ಅನುಸರಿಸಿ '
                                                                                                          'ಮತ್ತು '
                                                                                                          'ನೈಸರ್ಗಿಕ '
                                                                                                          'ಶತ್ರುಗಳ '
                                                                                                          'ಸಂಖ್ಯೆಯನ್ನೂ '
                                                                                                          'ಪರಿಗಣಿಸಿ.',
        'Select only insecticides currently registered for the specific pest and rice crop in India.': 'ಭಾರತದಲ್ಲಿ '
                                                                                                       'ಈ '
                                                                                                       'ನಿರ್ದಿಷ್ಟ '
                                                                                                       'ಕೀಟ '
                                                                                                       'ಮತ್ತು '
                                                                                                       'ಭತ್ತದ '
                                                                                                       'ಬೆಳೆಗೆ '
                                                                                                       'ಪ್ರಸ್ತುತ '
                                                                                                       'ನೋಂದಾಯಿತವಾಗಿರುವ '
                                                                                                       'ಕೀಟನಾಶಕಗಳನ್ನು '
                                                                                                       'ಮಾತ್ರ '
                                                                                                       'ಆಯ್ಕೆಮಾಡಿ.',
        'Verify the current CIBRC registration and approved product label before selecting a pesticide.': 'ಕೀಟನಾಶಕವನ್ನು '
                                                                                                          'ಆಯ್ಕೆಮಾಡುವ '
                                                                                                          'ಮೊದಲು '
                                                                                                          'ಪ್ರಸ್ತುತ '
                                                                                                          'CIBRC '
                                                                                                          'ನೋಂದಣಿ '
                                                                                                          'ಮತ್ತು '
                                                                                                          'ಅನುಮೋದಿತ '
                                                                                                          'ಉತ್ಪನ್ನ '
                                                                                                          'ಲೇಬಲ್ '
                                                                                                          'ಪರಿಶೀಲಿಸಿ.',
        'Follow the approved label for application method, dose, protective equipment and waiting period.': 'ಬಳಸುವ '
                                                                                                            'ವಿಧಾನ, '
                                                                                                            'ಪ್ರಮಾಣ, '
                                                                                                            'ರಕ್ಷಣಾ '
                                                                                                            'ಸಾಧನಗಳು '
                                                                                                            'ಮತ್ತು '
                                                                                                            'ಕಾಯುವ '
                                                                                                            'ಅವಧಿಗೆ '
                                                                                                            'ಅನುಮೋದಿತ '
                                                                                                            'ಲೇಬಲ್ '
                                                                                                            'ಸೂಚನೆಗಳನ್ನು '
                                                                                                            'ಅನುಸರಿಸಿ.',
        'Avoid unnecessary broad-spectrum insecticides because they may destroy natural enemies and contribute to pest resurgence.': 'ನೈಸರ್ಗಿಕ '
                                                                                                                                     'ಶತ್ರುಗಳನ್ನು '
                                                                                                                                     'ನಾಶಮಾಡಿ '
                                                                                                                                     'ಕೀಟಗಳ '
                                                                                                                                     'ಮರುಹಾವಳಿಗೆ '
                                                                                                                                     'ಕಾರಣವಾಗಬಹುದಾದ '
                                                                                                                                     'ವ್ಯಾಪಕ '
                                                                                                                                     'ಪರಿಣಾಮದ '
                                                                                                                                     'ಕೀಟನಾಶಕಗಳ '
                                                                                                                                     'ಅನಗತ್ಯ '
                                                                                                                                     'ಬಳಕೆಯನ್ನು '
                                                                                                                                     'ತಪ್ಪಿಸಿ.',
        'Do not apply pesticides solely on the basis of the AI prediction.': 'AI ಮುನ್ಸೂಚನೆಯೊಂದರ ಆಧಾರದ ಮೇಲೆ '
                                                                             'ಮಾತ್ರ ಕೀಟನಾಶಕಗಳನ್ನು ಬಳಸಬೇಡಿ.',
        'Use these thresholds as monitoring and decision-support references. They are not automatic instructions to apply pesticides.': 'ಈ '
                                                                                                                                        'ಮಿತಿಗಳನ್ನು '
                                                                                                                                        'ಮೇಲ್ವಿಚಾರಣೆ '
                                                                                                                                        'ಮತ್ತು '
                                                                                                                                        'ನಿರ್ಧಾರ '
                                                                                                                                        'ಕೈಗೊಳ್ಳಲು '
                                                                                                                                        'ಸಹಾಯಕ '
                                                                                                                                        'ಉಲ್ಲೇಖಗಳಾಗಿ '
                                                                                                                                        'ಬಳಸಿ. '
                                                                                                                                        'ಇವು '
                                                                                                                                        'ಕೀಟನಾಶಕ '
                                                                                                                                        'ಸಿಂಪಡಿಸಲು '
                                                                                                                                        'ಸ್ವಯಂಚಾಲಿತ '
                                                                                                                                        'ಸೂಚನೆಗಳಲ್ಲ.',
        'Monitoring Reference: TNAU WBPH economic threshold guidance — Condition: When predatory spiders are absent — Threshold: 1 hopper per tiller — Note: TNAU lists this as an economic threshold reference. Confirm its applicability to the local crop stage and field conditions before taking management decisions.': 'ಮೇಲ್ವಿಚಾರಣಾ '
                                                                                                                                                                                                                                                                                                                              'ಉಲ್ಲೇಖ: '
                                                                                                                                                                                                                                                                                                                              'TNAU '
                                                                                                                                                                                                                                                                                                                              'WBPH '
                                                                                                                                                                                                                                                                                                                              'ಆರ್ಥಿಕ '
                                                                                                                                                                                                                                                                                                                              'ನಷ್ಟ '
                                                                                                                                                                                                                                                                                                                              'ಮಿತಿ '
                                                                                                                                                                                                                                                                                                                              'ಮಾರ್ಗದರ್ಶನ '
                                                                                                                                                                                                                                                                                                                              '— '
                                                                                                                                                                                                                                                                                                                              'ಪರಿಸ್ಥಿತಿ: '
                                                                                                                                                                                                                                                                                                                              'ಬೇಟೆಯಾಡುವ '
                                                                                                                                                                                                                                                                                                                              'ಜೇಡಗಳು '
                                                                                                                                                                                                                                                                                                                              'ಇಲ್ಲದಿದ್ದಾಗ '
                                                                                                                                                                                                                                                                                                                              '— '
                                                                                                                                                                                                                                                                                                                              'ಮಿತಿ: '
                                                                                                                                                                                                                                                                                                                              'ಪ್ರತಿ '
                                                                                                                                                                                                                                                                                                                              'ಪೈರಿಗೆ '
                                                                                                                                                                                                                                                                                                                              '1 '
                                                                                                                                                                                                                                                                                                                              'ಹಾಪರ್ '
                                                                                                                                                                                                                                                                                                                              '— '
                                                                                                                                                                                                                                                                                                                              'ಟಿಪ್ಪಣಿ: '
                                                                                                                                                                                                                                                                                                                              'TNAU '
                                                                                                                                                                                                                                                                                                                              'ಇದನ್ನು '
                                                                                                                                                                                                                                                                                                                              'ಆರ್ಥಿಕ '
                                                                                                                                                                                                                                                                                                                              'ನಷ್ಟ '
                                                                                                                                                                                                                                                                                                                              'ಮಿತಿಯ '
                                                                                                                                                                                                                                                                                                                              'ಉಲ್ಲೇಖವಾಗಿ '
                                                                                                                                                                                                                                                                                                                              'ನೀಡಿದೆ. '
                                                                                                                                                                                                                                                                                                                              'ನಿರ್ವಹಣಾ '
                                                                                                                                                                                                                                                                                                                              'ನಿರ್ಧಾರ '
                                                                                                                                                                                                                                                                                                                              'ಕೈಗೊಳ್ಳುವ '
                                                                                                                                                                                                                                                                                                                              'ಮೊದಲು '
                                                                                                                                                                                                                                                                                                                              'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                                                                                                              'ಬೆಳೆ '
                                                                                                                                                                                                                                                                                                                              'ಹಂತ '
                                                                                                                                                                                                                                                                                                                              'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                                              'ಹೊಲದ '
                                                                                                                                                                                                                                                                                                                              'ಪರಿಸ್ಥಿತಿಗೆ '
                                                                                                                                                                                                                                                                                                                              'ಇದು '
                                                                                                                                                                                                                                                                                                                              'ಅನ್ವಯಿಸುತ್ತದೆಯೇ '
                                                                                                                                                                                                                                                                                                                              'ಎಂದು '
                                                                                                                                                                                                                                                                                                                              'ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.',
        'Monitoring Reference: TNAU WBPH economic threshold guidance — Condition: When one predatory spider per hill is present — Threshold: 2 hoppers per tiller — Note: TNAU lists this threshold under the stated predator condition. Use local agricultural extension advice before deciding on intervention.': 'ಮೇಲ್ವಿಚಾರಣಾ '
                                                                                                                                                                                                                                                                                                                    'ಉಲ್ಲೇಖ: '
                                                                                                                                                                                                                                                                                                                    'TNAU '
                                                                                                                                                                                                                                                                                                                    'WBPH '
                                                                                                                                                                                                                                                                                                                    'ಆರ್ಥಿಕ '
                                                                                                                                                                                                                                                                                                                    'ನಷ್ಟ '
                                                                                                                                                                                                                                                                                                                    'ಮಿತಿ '
                                                                                                                                                                                                                                                                                                                    'ಮಾರ್ಗದರ್ಶನ '
                                                                                                                                                                                                                                                                                                                    '— '
                                                                                                                                                                                                                                                                                                                    'ಪರಿಸ್ಥಿತಿ: '
                                                                                                                                                                                                                                                                                                                    'ಪ್ರತಿ '
                                                                                                                                                                                                                                                                                                                    'ದಿಬ್ಬಕ್ಕೆ '
                                                                                                                                                                                                                                                                                                                    'ಒಂದು '
                                                                                                                                                                                                                                                                                                                    'ಬೇಟೆಯಾಡುವ '
                                                                                                                                                                                                                                                                                                                    'ಜೇಡ '
                                                                                                                                                                                                                                                                                                                    'ಇದ್ದಾಗ '
                                                                                                                                                                                                                                                                                                                    '— '
                                                                                                                                                                                                                                                                                                                    'ಮಿತಿ: '
                                                                                                                                                                                                                                                                                                                    'ಪ್ರತಿ '
                                                                                                                                                                                                                                                                                                                    'ಪೈರಿಗೆ '
                                                                                                                                                                                                                                                                                                                    '2 '
                                                                                                                                                                                                                                                                                                                    'ಹಾಪರ್\u200cಗಳು '
                                                                                                                                                                                                                                                                                                                    '— '
                                                                                                                                                                                                                                                                                                                    'ಟಿಪ್ಪಣಿ: '
                                                                                                                                                                                                                                                                                                                    'TNAU '
                                                                                                                                                                                                                                                                                                                    'ಈ '
                                                                                                                                                                                                                                                                                                                    'ಬೇಟೆಗಾರ '
                                                                                                                                                                                                                                                                                                                    'ಜೀವಿಯ '
                                                                                                                                                                                                                                                                                                                    'ಸ್ಥಿತಿಗೆ '
                                                                                                                                                                                                                                                                                                                    'ಅನುಗುಣವಾಗಿ '
                                                                                                                                                                                                                                                                                                                    'ಈ '
                                                                                                                                                                                                                                                                                                                    'ಮಿತಿಯನ್ನು '
                                                                                                                                                                                                                                                                                                                    'ನೀಡಿದೆ. '
                                                                                                                                                                                                                                                                                                                    'ಕ್ರಮ '
                                                                                                                                                                                                                                                                                                                    'ಕೈಗೊಳ್ಳುವ '
                                                                                                                                                                                                                                                                                                                    'ಮೊದಲು '
                                                                                                                                                                                                                                                                                                                    'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                                                                                                    'ಕೃಷಿ '
                                                                                                                                                                                                                                                                                                                    'ವಿಸ್ತರಣಾ '
                                                                                                                                                                                                                                                                                                                    'ಅಧಿಕಾರಿಗಳ '
                                                                                                                                                                                                                                                                                                                    'ಸಲಹೆ '
                                                                                                                                                                                                                                                                                                                    'ಪಡೆಯಿರಿ.',
        'Monitoring Indicator: Early infestation — Signs: Presence of hoppers near the plant base without extensive visible crop damage.': 'ಮೇಲ್ವಿಚಾರಣಾ '
                                                                                                                                           'ಸೂಚಕ: '
                                                                                                                                           'ಆರಂಭಿಕ '
                                                                                                                                           'ಕೀಟಬಾಧೆ '
                                                                                                                                           '— '
                                                                                                                                           'ಲಕ್ಷಣಗಳು: '
                                                                                                                                           'ಹೆಚ್ಚಿನ '
                                                                                                                                           'ಗೋಚರ '
                                                                                                                                           'ಬೆಳೆ '
                                                                                                                                           'ಹಾನಿಯಿಲ್ಲದೆ '
                                                                                                                                           'ಸಸ್ಯದ '
                                                                                                                                           'ಬುಡದ '
                                                                                                                                           'ಬಳಿ '
                                                                                                                                           'ಹಾಪರ್\u200cಗಳು '
                                                                                                                                           'ಕಾಣಿಸಿಕೊಳ್ಳುವುದು.',
        'Monitoring Indicator: Severe infestation — Signs: Increasing hopper numbers, yellowing, stunted growth and visible patches of hopper burn.': 'ಮೇಲ್ವಿಚಾರಣಾ '
                                                                                                                                                      'ಸೂಚಕ: '
                                                                                                                                                      'ತೀವ್ರ '
                                                                                                                                                      'ಕೀಟಬಾಧೆ '
                                                                                                                                                      '— '
                                                                                                                                                      'ಲಕ್ಷಣಗಳು: '
                                                                                                                                                      'ಹಾಪರ್\u200cಗಳ '
                                                                                                                                                      'ಸಂಖ್ಯೆ '
                                                                                                                                                      'ಹೆಚ್ಚಾಗುವುದು, '
                                                                                                                                                      'ಎಲೆ '
                                                                                                                                                      'ಹಳದಿಯಾಗುವುದು, '
                                                                                                                                                      'ಬೆಳವಣಿಗೆ '
                                                                                                                                                      'ಕುಂಠಿತವಾಗುವುದು '
                                                                                                                                                      'ಮತ್ತು '
                                                                                                                                                      'ಹಾಪರ್ '
                                                                                                                                                      'ಬರ್ನ್\u200cನ '
                                                                                                                                                      'ಒಣಗಿದ '
                                                                                                                                                      'ಪ್ರದೇಶಗಳು '
                                                                                                                                                      'ಕಾಣಿಸಿಕೊಳ್ಳುವುದು.',
        'No specific product has been verified for this pest and crop in the current database. Consult local agricultural extension guidance before selecting a product.': 'ಪ್ರಸ್ತುತ '
                                                                                                                                                                           'ಡೇಟಾಬೇಸ್\u200cನಲ್ಲಿ '
                                                                                                                                                                           'ಈ '
                                                                                                                                                                           'ಕೀಟ '
                                                                                                                                                                           'ಮತ್ತು '
                                                                                                                                                                           'ಬೆಳೆಗೆ '
                                                                                                                                                                           'ಯಾವುದೇ '
                                                                                                                                                                           'ನಿರ್ದಿಷ್ಟ '
                                                                                                                                                                           'ಉತ್ಪನ್ನವನ್ನು '
                                                                                                                                                                           'ಪರಿಶೀಲಿಸಿ '
                                                                                                                                                                           'ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ. '
                                                                                                                                                                           'ಉತ್ಪನ್ನ '
                                                                                                                                                                           'ಆಯ್ಕೆಮಾಡುವ '
                                                                                                                                                                           'ಮೊದಲು '
                                                                                                                                                                           'ಸ್ಥಳೀಯ '
                                                                                                                                                                           'ಕೃಷಿ '
                                                                                                                                                                           'ವಿಸ್ತರಣಾ '
                                                                                                                                                                           'ಮಾರ್ಗದರ್ಶನ '
                                                                                                                                                                           'ಪಡೆಯಿರಿ.',
        'Cost information is not yet available. Prices will be added after local product and application costs are verified.': 'ವೆಚ್ಚದ '
                                                                                                                               'ಮಾಹಿತಿ '
                                                                                                                               'ಇನ್ನೂ '
                                                                                                                               'ಲಭ್ಯವಿಲ್ಲ. '
                                                                                                                               'ಸ್ಥಳೀಯ '
                                                                                                                               'ಉತ್ಪನ್ನ '
                                                                                                                               'ಮತ್ತು '
                                                                                                                               'ಬಳಕೆ '
                                                                                                                               'ವೆಚ್ಚಗಳನ್ನು '
                                                                                                                               'ಪರಿಶೀಲಿಸಿದ '
                                                                                                                               'ನಂತರ '
                                                                                                                               'ಬೆಲೆಗಳನ್ನು '
                                                                                                                               'ಸೇರಿಸಲಾಗುತ್ತದೆ.',
        'Maintain suitable spacing between rice plants.': 'ಭತ್ತದ ಸಸ್ಯಗಳ ನಡುವೆ ಸೂಕ್ತ ಅಂತರವನ್ನು ಕಾಪಾಡಿಕೊಳ್ಳಿ.',
        'Monitor the base of rice plants regularly.': 'ಭತ್ತದ ಸಸ್ಯಗಳ ಬುಡವನ್ನು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.',
        'Conserve spiders, parasitoids and other natural enemies.': 'ಜೇಡಗಳು, ಪರಾವಲಂಬಿ ಜೀವಿಗಳು ಮತ್ತು ಇತರ '
                                                                    'ನೈಸರ್ಗಿಕ ಶತ್ರುಗಳನ್ನು ಸಂರಕ್ಷಿಸಿ.',
        'Follow synchronized planting and suitable crop management practices.': 'ಸಮನ್ವಯಿತ ನಾಟಿ ಮತ್ತು ಸೂಕ್ತ '
                                                                                'ಬೆಳೆ ನಿರ್ವಹಣಾ ಪದ್ಧತಿಗಳನ್ನು '
                                                                                'ಅನುಸರಿಸಿ.',
        'Maintain field sanitation after harvesting.': 'ಕೊಯ್ಲಿನ ನಂತರ ಹೊಲವನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ.',
        'Avoid unnecessary pesticide applications that may cause pest resurgence.': 'ಕೀಟಗಳ ಮರುಹಾವಳಿಗೆ '
                                                                                    'ಕಾರಣವಾಗಬಹುದಾದ ಅನಗತ್ಯ '
                                                                                    'ಕೀಟನಾಶಕ ಬಳಕೆಯನ್ನು '
                                                                                    'ತಪ್ಪಿಸಿ.',
        'Inspect rice tillers regularly and record hopper numbers. Monitor the presence of natural enemies and signs of hopper burn. Compare field observations with locally applicable thresholds. Reassess the infestation after management and consult agricultural extension personnel before further intervention.': 'ಭತ್ತದ '
                                                                                                                                                                                                                                                                                                                          'ಪೈರುಗಳನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ನಿಯಮಿತವಾಗಿ '
                                                                                                                                                                                                                                                                                                                          'ಪರಿಶೀಲಿಸಿ '
                                                                                                                                                                                                                                                                                                                          'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                                          'ಹಾಪರ್\u200cಗಳ '
                                                                                                                                                                                                                                                                                                                          'ಸಂಖ್ಯೆಯನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ದಾಖಲಿಸಿ. '
                                                                                                                                                                                                                                                                                                                          'ನೈಸರ್ಗಿಕ '
                                                                                                                                                                                                                                                                                                                          'ಶತ್ರುಗಳ '
                                                                                                                                                                                                                                                                                                                          'ಇರುವಿಕೆ '
                                                                                                                                                                                                                                                                                                                          'ಮತ್ತು '
                                                                                                                                                                                                                                                                                                                          'ಹಾಪರ್ '
                                                                                                                                                                                                                                                                                                                          'ಬರ್ನ್ '
                                                                                                                                                                                                                                                                                                                          'ಲಕ್ಷಣಗಳನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ಗಮನಿಸಿ. '
                                                                                                                                                                                                                                                                                                                          'ಹೊಲದ '
                                                                                                                                                                                                                                                                                                                          'ಪರಿಶೀಲನೆಗಳನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ಸ್ಥಳೀಯವಾಗಿ '
                                                                                                                                                                                                                                                                                                                          'ಅನ್ವಯಿಸುವ '
                                                                                                                                                                                                                                                                                                                          'ಮಿತಿಗಳೊಂದಿಗೆ '
                                                                                                                                                                                                                                                                                                                          'ಹೋಲಿಸಿ. '
                                                                                                                                                                                                                                                                                                                          'ನಿರ್ವಹಣೆಯ '
                                                                                                                                                                                                                                                                                                                          'ನಂತರ '
                                                                                                                                                                                                                                                                                                                          'ಕೀಟಬಾಧೆಯನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ಮರುಮೌಲ್ಯಮಾಪನ '
                                                                                                                                                                                                                                                                                                                          'ಮಾಡಿ; '
                                                                                                                                                                                                                                                                                                                          'ಮುಂದಿನ '
                                                                                                                                                                                                                                                                                                                          'ಕ್ರಮಕ್ಕೂ '
                                                                                                                                                                                                                                                                                                                          'ಮೊದಲು '
                                                                                                                                                                                                                                                                                                                          'ಕೃಷಿ '
                                                                                                                                                                                                                                                                                                                          'ವಿಸ್ತರಣಾ '
                                                                                                                                                                                                                                                                                                                          'ಸಿಬ್ಬಂದಿಯನ್ನು '
                                                                                                                                                                                                                                                                                                                          'ಸಂಪರ್ಕಿಸಿ.',
        'Follow the actions and inspection stages recorded in the verified pest recommendation database.': 'ಪರಿಶೀಲಿತ '
                                                                                                           'ಕೀಟ '
                                                                                                           'ಶಿಫಾರಸು '
                                                                                                           'ಡೇಟಾಬೇಸ್\u200cನಲ್ಲಿ '
                                                                                                           'ದಾಖಲಿಸಿರುವ '
                                                                                                           'ಕ್ರಮಗಳು '
                                                                                                           'ಮತ್ತು '
                                                                                                           'ಪರಿಶೀಲನಾ '
                                                                                                           'ಹಂತಗಳನ್ನು '
                                                                                                           'ಅನುಸರಿಸಿ.',
        'Inspect the lower portions of rice plants and tillers for nymphs and adult WBPH.': 'ಭತ್ತದ ಸಸ್ಯಗಳ '
                                                                                            'ಕೆಳಭಾಗ ಮತ್ತು '
                                                                                            'ಪೈರುಗಳಲ್ಲಿ WBPH '
                                                                                            'ಮರಿ ಹಾಗೂ '
                                                                                            'ಪೂರ್ಣವಯಸ್ಕ '
                                                                                            'ಕೀಟಗಳಿವೆಯೇ ಎಂದು '
                                                                                            'ಪರಿಶೀಲಿಸಿ.',
        'Look for yellowing leaves, stunted growth and early hopper burn symptoms.': 'ಎಲೆ ಹಳದಿಯಾಗುವುದು, '
                                                                                     'ಬೆಳವಣಿಗೆ '
                                                                                     'ಕುಂಠಿತವಾಗುವುದು ಮತ್ತು '
                                                                                     'ಹಾಪರ್ ಬರ್ನ್\u200cನ '
                                                                                     'ಆರಂಭಿಕ ಲಕ್ಷಣಗಳನ್ನು '
                                                                                     'ಗಮನಿಸಿ.',
        'Count the number of hoppers on representative rice tillers.': 'ಪ್ರತಿನಿಧಿ ಭತ್ತದ ಪೈರುಗಳಲ್ಲಿರುವ '
                                                                       'ಹಾಪರ್\u200cಗಳ ಸಂಖ್ಯೆಯನ್ನು ಎಣಿಸಿ.',
        'Observe the presence of spiders and other beneficial insects.': 'ಜೇಡಗಳು ಮತ್ತು ಇತರ ಉಪಯುಕ್ತ ಕೀಟಗಳ '
                                                                         'ಇರುವಿಕೆಯನ್ನು ಗಮನಿಸಿ.',
        'Record affected field locations and the crop growth stage.': 'ಬಾಧಿತ ಹೊಲದ ಸ್ಥಳಗಳು ಮತ್ತು ಬೆಳೆಯ '
                                                                      'ಬೆಳವಣಿಗೆಯ ಹಂತವನ್ನು ದಾಖಲಿಸಿ.',
        'Confirm pest identification before considering any treatment.': 'ಯಾವುದೇ ಚಿಕಿತ್ಸೆಯನ್ನು ಪರಿಗಣಿಸುವ '
                                                                         'ಮೊದಲು ಕೀಟದ ಗುರುತನ್ನು ದೃಢೀಕರಿಸಿ.',
        'Repeat field inspections and record changes in hopper populations.': 'ಹೊಲದ ಪರಿಶೀಲನೆಯನ್ನು ಮರುಕಳಿಸಿ '
                                                                              'ಮತ್ತು ಹಾಪರ್\u200cಗಳ '
                                                                              'ಸಂಖ್ಯೆಯಲ್ಲಿನ ಬದಲಾವಣೆಗಳನ್ನು '
                                                                              'ದಾಖಲಿಸಿ.',
        'Compare observed hopper numbers with locally applicable monitoring thresholds.': 'ಗಮನಿಸಿದ '
                                                                                          'ಹಾಪರ್\u200cಗಳ '
                                                                                          'ಸಂಖ್ಯೆಯನ್ನು '
                                                                                          'ಸ್ಥಳೀಯವಾಗಿ '
                                                                                          'ಅನ್ವಯಿಸುವ '
                                                                                          'ಮೇಲ್ವಿಚಾರಣಾ '
                                                                                          'ಮಿತಿಗಳೊಂದಿಗೆ '
                                                                                          'ಹೋಲಿಸಿ.',
        'Maintain suitable water management and field spacing.': 'ಸೂಕ್ತ ನೀರಿನ ನಿರ್ವಹಣೆ ಮತ್ತು ಹೊಲದಲ್ಲಿನ ಸಸ್ಯ '
                                                                 'ಅಂತರವನ್ನು ಕಾಪಾಡಿಕೊಳ್ಳಿ.',
        'Conserve natural predators and parasitoids.': 'ನೈಸರ್ಗಿಕ ಬೇಟೆಗಾರರು ಮತ್ತು ಪರಾವಲಂಬಿ ಜೀವಿಗಳನ್ನು '
                                                       'ಸಂರಕ್ಷಿಸಿ.',
        'Consider locally validated botanical or biological management options.': 'ಸ್ಥಳೀಯವಾಗಿ ಪರಿಶೀಲಿತ '
                                                                                  'ಸಸ್ಯಾಧಾರಿತ ಅಥವಾ ಜೈವಿಕ '
                                                                                  'ನಿರ್ವಹಣಾ ಆಯ್ಕೆಗಳನ್ನು '
                                                                                  'ಪರಿಗಣಿಸಿ.',
        'Consult agricultural extension personnel if pest populations continue to increase.': 'ಕೀಟಗಳ ಸಂಖ್ಯೆ '
                                                                                              'ಹೆಚ್ಚುತ್ತಲೇ '
                                                                                              'ಇದ್ದರೆ ಕೃಷಿ '
                                                                                              'ವಿಸ್ತರಣಾ '
                                                                                              'ಸಿಬ್ಬಂದಿಯನ್ನು '
                                                                                              'ಸಂಪರ್ಕಿಸಿ.',
        'Follow balanced and split fertilizer application.': 'ರಸಗೊಬ್ಬರಗಳನ್ನು ಸಮತೋಲಿತವಾಗಿ ಮತ್ತು ವಿಭಜಿತ '
                                                             'ಪ್ರಮಾಣಗಳಲ್ಲಿ ಬಳಸಿ.',
        'Coordinate planting schedules with neighbouring farmers where feasible.': 'ಸಾಧ್ಯವಾದಲ್ಲಿ ನೆರೆಹೊರೆಯ '
                                                                                   'ರೈತರೊಂದಿಗೆ ನಾಟಿ '
                                                                                   'ವೇಳಾಪಟ್ಟಿಯನ್ನು '
                                                                                   'ಸಮನ್ವಯಗೊಳಿಸಿ.',
        'Maintain suitable post-harvest field sanitation.': 'ಕೊಯ್ಲಿನ ನಂತರ ಹೊಲದ ಸೂಕ್ತ ಸ್ವಚ್ಛತೆಯನ್ನು ಕಾಪಾಡಿ.',
        'Monitor rice fields regularly throughout the growing season.': 'ಬೆಳೆಯುವ ಋತುವಿನಾದ್ಯಂತ ಭತ್ತದ '
                                                                        'ಹೊಲಗಳನ್ನು ನಿಯಮಿತವಾಗಿ ಮೇಲ್ವಿಚಾರಣೆ '
                                                                        'ಮಾಡಿ.',
        'Adopt integrated pest management practices to reduce future infestation and protect beneficial insects.': 'ಭವಿಷ್ಯದ '
                                                                                                                   'ಕೀಟಬಾಧೆಯನ್ನು '
                                                                                                                   'ಕಡಿಮೆ '
                                                                                                                   'ಮಾಡಲು '
                                                                                                                   'ಮತ್ತು '
                                                                                                                   'ಉಪಯುಕ್ತ '
                                                                                                                   'ಕೀಟಗಳನ್ನು '
                                                                                                                   'ರಕ್ಷಿಸಲು '
                                                                                                                   'ಸಮಗ್ರ '
                                                                                                                   'ಕೀಟ '
                                                                                                                   'ನಿರ್ವಹಣಾ '
                                                                                                                   'ಪದ್ಧತಿಗಳನ್ನು '
                                                                                                                   'ಅನುಸರಿಸಿ.',
        'As specified in the inspection guidance': 'ಪರಿಶೀಲನಾ ಮಾರ್ಗದರ್ಶನದಲ್ಲಿ ಸೂಚಿಸಿದಂತೆ',
        'Inspect the base of rice tillers for nymphs and adults. Record hopper numbers and observe natural enemies.': 'ಭತ್ತದ '
                                                                                                                      'ಪೈರುಗಳ '
                                                                                                                      'ಬುಡದಲ್ಲಿ '
                                                                                                                      'ಮರಿ '
                                                                                                                      'ಮತ್ತು '
                                                                                                                      'ಪೂರ್ಣವಯಸ್ಕ '
                                                                                                                      'ಕೀಟಗಳಿವೆಯೇ '
                                                                                                                      'ಎಂದು '
                                                                                                                      'ಪರಿಶೀಲಿಸಿ. '
                                                                                                                      'ಹಾಪರ್\u200cಗಳ '
                                                                                                                      'ಸಂಖ್ಯೆಯನ್ನು '
                                                                                                                      'ದಾಖಲಿಸಿ '
                                                                                                                      'ಮತ್ತು '
                                                                                                                      'ನೈಸರ್ಗಿಕ '
                                                                                                                      'ಶತ್ರುಗಳನ್ನು '
                                                                                                                      'ಗಮನಿಸಿ.',
        'Recount hoppers at representative field locations. Check for yellowing, stunted growth and hopper burn.': 'ಹೊಲದ '
                                                                                                                   'ಪ್ರತಿನಿಧಿ '
                                                                                                                   'ಸ್ಥಳಗಳಲ್ಲಿ '
                                                                                                                   'ಹಾಪರ್\u200cಗಳನ್ನು '
                                                                                                                   'ಮತ್ತೆ '
                                                                                                                   'ಎಣಿಸಿ. '
                                                                                                                   'ಎಲೆಗಳ '
                                                                                                                   'ಹಳದಿಯಾಗುವಿಕೆ, '
                                                                                                                   'ಕುಂಠಿತ '
                                                                                                                   'ಬೆಳವಣಿಗೆ '
                                                                                                                   'ಮತ್ತು '
                                                                                                                   'ಹಾಪರ್ '
                                                                                                                   'ಬರ್ನ್ '
                                                                                                                   'ಲಕ್ಷಣಗಳನ್ನು '
                                                                                                                   'ಪರಿಶೀಲಿಸಿ.',
        'Inspect the field again to assess hopper population changes, crop recovery and natural enemy activity.': 'ಹಾಪರ್\u200cಗಳ '
                                                                                                                  'ಸಂಖ್ಯೆಯಲ್ಲಿನ '
                                                                                                                  'ಬದಲಾವಣೆ, '
                                                                                                                  'ಬೆಳೆಯ '
                                                                                                                  'ಚೇತರಿಕೆ '
                                                                                                                  'ಮತ್ತು '
                                                                                                                  'ನೈಸರ್ಗಿಕ '
                                                                                                                  'ಶತ್ರುಗಳ '
                                                                                                                  'ಚಟುವಟಿಕೆಯನ್ನು '
                                                                                                                  'ಅಂದಾಜಿಸಲು '
                                                                                                                  'ಹೊಲವನ್ನು '
                                                                                                                  'ಮತ್ತೊಮ್ಮೆ '
                                                                                                                  'ಪರಿಶೀಲಿಸಿ.',
        'Brand information below is mapped to the detected rice pest. Manufacturer product information and online seller prices are reference data, not a substitute for the current container label or local agricultural advice.': 'ಕೆಳಗಿನ '
                                                                                                                                                                                                                                     'ಬ್ರ್ಯಾಂಡ್ '
                                                                                                                                                                                                                                     'ಮಾಹಿತಿಯನ್ನು '
                                                                                                                                                                                                                                     'ಪತ್ತೆಯಾದ '
                                                                                                                                                                                                                                     'ಭತ್ತದ '
                                                                                                                                                                                                                                     'ಕೀಟಕ್ಕೆ '
                                                                                                                                                                                                                                     'ಹೊಂದಿಸಲಾಗಿದೆ. '
                                                                                                                                                                                                                                     'ತಯಾರಕರ '
                                                                                                                                                                                                                                     'ಉತ್ಪನ್ನ '
                                                                                                                                                                                                                                     'ಮಾಹಿತಿ '
                                                                                                                                                                                                                                     'ಮತ್ತು '
                                                                                                                                                                                                                                     'ಆನ್\u200cಲೈನ್ '
                                                                                                                                                                                                                                     'ಮಾರಾಟಗಾರರ '
                                                                                                                                                                                                                                     'ಬೆಲೆಗಳು '
                                                                                                                                                                                                                                     'ಉಲ್ಲೇಖಕ್ಕಾಗಿ '
                                                                                                                                                                                                                                     'ಮಾತ್ರ; '
                                                                                                                                                                                                                                     'ಅವು '
                                                                                                                                                                                                                                     'ಪ್ರಸ್ತುತ '
                                                                                                                                                                                                                                     'ಉತ್ಪನ್ನದ '
                                                                                                                                                                                                                                     'ಡಬ್ಬಿಯ '
                                                                                                                                                                                                                                     'ಲೇಬಲ್ '
                                                                                                                                                                                                                                     'ಅಥವಾ '
                                                                                                                                                                                                                                     'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                     'ಕೃಷಿ '
                                                                                                                                                                                                                                     'ಸಲಹೆಗೆ '
                                                                                                                                                                                                                                     'ಪರ್ಯಾಯವಲ್ಲ.',
        'Price is an online listing snapshot, not a verified local retail price or MRP. Confirm current label and local availability.': 'ಈ '
                                                                                                                                        'ಬೆಲೆ '
                                                                                                                                        'ಆನ್\u200cಲೈನ್ '
                                                                                                                                        'ಪಟ್ಟಿಯಲ್ಲಿನ '
                                                                                                                                        'ಆ '
                                                                                                                                        'ಕ್ಷಣದ '
                                                                                                                                        'ಮಾಹಿತಿ '
                                                                                                                                        'ಮಾತ್ರ; '
                                                                                                                                        'ಇದು '
                                                                                                                                        'ದೃಢೀಕರಿಸಿದ '
                                                                                                                                        'ಸ್ಥಳೀಯ '
                                                                                                                                        'ಚಿಲ್ಲರೆ '
                                                                                                                                        'ಬೆಲೆ '
                                                                                                                                        'ಅಥವಾ '
                                                                                                                                        'MRP '
                                                                                                                                        'ಅಲ್ಲ. '
                                                                                                                                        'ಪ್ರಸ್ತುತ '
                                                                                                                                        'ಲೇಬಲ್ '
                                                                                                                                        'ಮತ್ತು '
                                                                                                                                        'ಸ್ಥಳೀಯ '
                                                                                                                                        'ಲಭ್ಯತೆಯನ್ನು '
                                                                                                                                        'ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.',
        'Use only if the current product container label confirms the crop-pest use, dose and safety directions. Online prices vary by seller and location.': 'ಪ್ರಸ್ತುತ '
                                                                                                                                                              'ಉತ್ಪನ್ನದ '
                                                                                                                                                              'ಡಬ್ಬಿಯ '
                                                                                                                                                              'ಲೇಬಲ್\u200cನಲ್ಲಿ '
                                                                                                                                                              'ಈ '
                                                                                                                                                              'ಬೆಳೆ-ಕೀಟ '
                                                                                                                                                              'ಬಳಕೆ, '
                                                                                                                                                              'ಪ್ರಮಾಣ '
                                                                                                                                                              'ಮತ್ತು '
                                                                                                                                                              'ಸುರಕ್ಷತಾ '
                                                                                                                                                              'ಸೂಚನೆಗಳು '
                                                                                                                                                              'ದೃಢಪಟ್ಟಿದ್ದರೆ '
                                                                                                                                                              'ಮಾತ್ರ '
                                                                                                                                                              'ಬಳಸಿ. '
                                                                                                                                                              'ಆನ್\u200cಲೈನ್ '
                                                                                                                                                              'ಬೆಲೆಗಳು '
                                                                                                                                                              'ಮಾರಾಟಗಾರ '
                                                                                                                                                              'ಮತ್ತು '
                                                                                                                                                              'ಸ್ಥಳಕ್ಕೆ '
                                                                                                                                                              'ಅನುಗುಣವಾಗಿ '
                                                                                                                                                              'ಬದಲಾಗುತ್ತವೆ.',
        'Pack sizes and prices are not yet available for this brand.': 'ಈ ಬ್ರ್ಯಾಂಡ್\u200cನ ಪ್ಯಾಕ್ ಗಾತ್ರಗಳು '
                                                                       'ಮತ್ತು ಬೆಲೆಗಳು ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ.',
        "Do not substitute Fax prices for Fisto. Confirm Fisto's own pack sizes and local price.": 'Fisto '
                                                                                                   'ಉತ್ಪನ್ನಕ್ಕೆ '
                                                                                                   'Fax '
                                                                                                   'ಬೆಲೆಗಳನ್ನು '
                                                                                                   'ಅನ್ವಯಿಸಬೇಡಿ. '
                                                                                                   'Fisto '
                                                                                                   'ಉತ್ಪನ್ನದ '
                                                                                                   'ಸ್ವಂತ '
                                                                                                   'ಪ್ಯಾಕ್ '
                                                                                                   'ಗಾತ್ರಗಳು '
                                                                                                   'ಮತ್ತು '
                                                                                                   'ಸ್ಥಳೀಯ '
                                                                                                   'ಬೆಲೆಯನ್ನು '
                                                                                                   'ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.',
        'Do not use price or pack data for other Imidacloprid brands. Verify exact Imicon Super label.': 'ಇತರ '
                                                                                                         'Imidacloprid '
                                                                                                         'ಬ್ರ್ಯಾಂಡ್\u200cಗಳ '
                                                                                                         'ಬೆಲೆ '
                                                                                                         'ಅಥವಾ '
                                                                                                         'ಪ್ಯಾಕ್ '
                                                                                                         'ಮಾಹಿತಿಯನ್ನು '
                                                                                                         'ಬಳಸಬೇಡಿ. '
                                                                                                         'Imicon '
                                                                                                         'Super '
                                                                                                         'ಉತ್ಪನ್ನದ '
                                                                                                         'ನಿಖರ '
                                                                                                         'ಲೇಬಲ್ '
                                                                                                         'ಪರಿಶೀಲಿಸಿ.',
        'Do not treat this as Benzpyrimoxan 10% SC. Confirm current product pack label and price.': 'ಇದನ್ನು '
                                                                                                    'Benzpyrimoxan '
                                                                                                    '10% SC '
                                                                                                    'ಎಂದು '
                                                                                                    'ಪರಿಗಣಿಸಬೇಡಿ. '
                                                                                                    'ಪ್ರಸ್ತುತ '
                                                                                                    'ಉತ್ಪನ್ನದ '
                                                                                                    'ಪ್ಯಾಕ್ '
                                                                                                    'ಲೇಬಲ್ '
                                                                                                    'ಮತ್ತು '
                                                                                                    'ಬೆಲೆಯನ್ನು '
                                                                                                    'ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.',
        "Enter your field area and select a product. The calculator displays the manufacturer's published dose range where available. Pack cost is estimated only when matching pack prices are present in the database.": 'ನಿಮ್ಮ '
                                                                                                                                                                                                                           'ಹೊಲದ '
                                                                                                                                                                                                                           'ವಿಸ್ತೀರ್ಣವನ್ನು '
                                                                                                                                                                                                                           'ನಮೂದಿಸಿ '
                                                                                                                                                                                                                           'ಮತ್ತು '
                                                                                                                                                                                                                           'ಉತ್ಪನ್ನವನ್ನು '
                                                                                                                                                                                                                           'ಆಯ್ಕೆಮಾಡಿ. '
                                                                                                                                                                                                                           'ಲಭ್ಯವಿದ್ದಲ್ಲಿ '
                                                                                                                                                                                                                           'ಕ್ಯಾಲ್ಕುಲೇಟರ್ '
                                                                                                                                                                                                                           'ತಯಾರಕರು '
                                                                                                                                                                                                                           'ಪ್ರಕಟಿಸಿದ '
                                                                                                                                                                                                                           'ಪ್ರಮಾಣದ '
                                                                                                                                                                                                                           'ವ್ಯಾಪ್ತಿಯನ್ನು '
                                                                                                                                                                                                                           'ತೋರಿಸುತ್ತದೆ. '
                                                                                                                                                                                                                           'ಹೊಂದುವ '
                                                                                                                                                                                                                           'ಪ್ಯಾಕ್ '
                                                                                                                                                                                                                           'ಬೆಲೆಗಳು '
                                                                                                                                                                                                                           'ಡೇಟಾಬೇಸ್\u200cನಲ್ಲಿ '
                                                                                                                                                                                                                           'ಇದ್ದಾಗ '
                                                                                                                                                                                                                           'ಮಾತ್ರ '
                                                                                                                                                                                                                           'ಪ್ಯಾಕ್ '
                                                                                                                                                                                                                           'ವೆಚ್ಚವನ್ನು '
                                                                                                                                                                                                                           'ಅಂದಾಜಿಸಲಾಗುತ್ತದೆ.',
        'Example: 2.5': 'ಉದಾಹರಣೆ: 2.5',
        'Maximum published rate (conservative pack estimate)': 'ಪ್ರಕಟಿತ ಗರಿಷ್ಠ ಪ್ರಮಾಣ (ಜಾಗರೂಕ ಪ್ಯಾಕ್ ಅಂದಾಜು)',
        'Online seller prices are indicative snapshots, not MRP or guaranteed local prices. Confirm the current product label, registration, price and local suitability before purchase or application. Do not apply a pesticide based only on an AI prediction.': 'ಆನ್\u200cಲೈನ್ '
                                                                                                                                                                                                                                                                    'ಮಾರಾಟಗಾರರ '
                                                                                                                                                                                                                                                                    'ಬೆಲೆಗಳು '
                                                                                                                                                                                                                                                                    'ಸೂಚಕ '
                                                                                                                                                                                                                                                                    'ಉಲ್ಲೇಖಗಳು '
                                                                                                                                                                                                                                                                    'ಮಾತ್ರ; '
                                                                                                                                                                                                                                                                    'ಅವು '
                                                                                                                                                                                                                                                                    'MRP '
                                                                                                                                                                                                                                                                    'ಅಥವಾ '
                                                                                                                                                                                                                                                                    'ಖಚಿತ '
                                                                                                                                                                                                                                                                    'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                                                    'ಬೆಲೆಗಳಲ್ಲ. '
                                                                                                                                                                                                                                                                    'ಖರೀದಿ '
                                                                                                                                                                                                                                                                    'ಅಥವಾ '
                                                                                                                                                                                                                                                                    'ಬಳಕೆಗೆ '
                                                                                                                                                                                                                                                                    'ಮೊದಲು '
                                                                                                                                                                                                                                                                    'ಪ್ರಸ್ತುತ '
                                                                                                                                                                                                                                                                    'ಉತ್ಪನ್ನದ '
                                                                                                                                                                                                                                                                    'ಲೇಬಲ್, '
                                                                                                                                                                                                                                                                    'ನೋಂದಣಿ, '
                                                                                                                                                                                                                                                                    'ಬೆಲೆ '
                                                                                                                                                                                                                                                                    'ಮತ್ತು '
                                                                                                                                                                                                                                                                    'ಸ್ಥಳೀಯ '
                                                                                                                                                                                                                                                                    'ಸೂಕ್ತತೆಯನ್ನು '
                                                                                                                                                                                                                                                                    'ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ. '
                                                                                                                                                                                                                                                                    'AI '
                                                                                                                                                                                                                                                                    'ಮುನ್ಸೂಚನೆಯೊಂದರ '
                                                                                                                                                                                                                                                                    'ಆಧಾರದ '
                                                                                                                                                                                                                                                                    'ಮೇಲೆ '
                                                                                                                                                                                                                                                                    'ಮಾತ್ರ '
                                                                                                                                                                                                                                                                    'ಕೀಟನಾಶಕವನ್ನು '
                                                                                                                                                                                                                                                                    'ಬಳಸಬೇಡಿ.',
        'Not confirmed for this brand. Quantity calculation is disabled.': 'ಈ ಬ್ರ್ಯಾಂಡ್\u200cಗೆ ಪ್ರಮಾಣ '
                                                                           'ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ. ಪ್ರಮಾಣದ '
                                                                           'ಲೆಕ್ಕಾಚಾರವನ್ನು '
                                                                           'ನಿಷ್ಕ್ರಿಯಗೊಳಿಸಲಾಗಿದೆ.',
        'Not Added Current Brand Label Dose Not Confirmed': 'ಸೇರಿಸಲಾಗಿಲ್ಲ: ಪ್ರಸ್ತುತ ಬ್ರ್ಯಾಂಡ್ ಲೇಬಲ್\u200cನ '
                                                            'ಪ್ರಮಾಣ ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ',
        'Manufacturer Page Reference Verify Current Pack Label': 'ತಯಾರಕರ ಪುಟದ ಉಲ್ಲೇಖ; ಪ್ರಸ್ತುತ ಪ್ಯಾಕ್ ಲೇಬಲ್ '
                                                                 'ಪರಿಶೀಲಿಸಿ',
        'Short-term action': 'ಅಲ್ಪಾವಧಿಯ ಕ್ರಮ',
        'Follow-up management': 'ಮುಂದುವರಿದ ನಿರ್ವಹಣೆ',
        'Long-term action': 'ದೀರ್ಘಕಾಲೀನ ಕ್ರಮ',
        'Regular monitoring': 'ನಿಯಮಿತ ಮೇಲ್ವಿಚಾರಣೆ',
        'Minimum published rate': 'ಪ್ರಕಟಿತ ಕನಿಷ್ಠ ಪ್ರಮಾಣ',
        'Price not found': 'ಬೆಲೆ ಲಭ್ಯವಿಲ್ಲ',
        'checked': 'ಪರಿಶೀಲಿಸಿದ ದಿನಾಂಕ'},
 'te': {'Fungal disease': 'శిలీంధ్ర వ్యాధి',
        'Bacterial disease': 'బ్యాక్టీరియా వ్యాధి',
        'Viral disease': 'వైరస్ వ్యాధి',
        'Oomycete disease': 'ఊమైసీట్ వ్యాధి',
        'Healthy / no disease detected': 'ఆరోగ్యంగా ఉంది / వ్యాధి గుర్తించబడలేదు',
        'No disease indicated by classifier': 'వర్గీకరణ నమూనా ప్రకారం వ్యాధి సూచన లేదు',
        'No clear disease symptoms identified by the image classifier.': 'చిత్ర వర్గీకరణ నమూనా స్పష్టమైన '
                                                                         'వ్యాధి లక్షణాలను గుర్తించలేదు.',
        'Continue routine monitoring': 'క్రమం తప్పకుండా పర్యవేక్షణ కొనసాగించండి.',
        'Continue orchard monitoring': 'తోట పర్యవేక్షణను కొనసాగించండి.',
        'Continue field scouting': 'పొలాన్ని క్రమం తప్పకుండా పరిశీలించండి.',
        'Maintain balanced fertilizer application.': 'సమతుల్య ఎరువుల వినియోగాన్ని కొనసాగించండి.',
        'Use clean planting material': 'శుభ్రమైన నాటే పదార్థాన్ని ఉపయోగించండి.',
        'Use locally recommended resistant or tolerant rice varieties.': 'స్థానికంగా సిఫార్సు చేసిన '
                                                                         'తెగుళ్లను తట్టుకునే లేదా నిరోధక '
                                                                         'వరి రకాలను ఉపయోగించండి.',
        'Avoid excessive nitrogen fertilizer application.': 'అధిక నత్రజని ఎరువుల వాడకాన్ని నివారించండి.',
        'Conserve beneficial insects and natural enemies.': 'ఉపయోగకరమైన కీటకాలు మరియు సహజ శత్రువులను '
                                                            'సంరక్షించండి.',
        'Inspect representative plants and confirm the pest in the field.': 'ప్రతినిధి మొక్కలను పరిశీలించి '
                                                                            'పొలంలో పురుగు గుర్తింపును '
                                                                            'నిర్ధారించండి.',
        'Record crop stage, affected plants and visible damage.': 'పంట దశ, ప్రభావిత మొక్కలు మరియు కనిపించే '
                                                                  'నష్టాన్ని నమోదు చేయండి.',
        'Avoid pesticide application based only on the model prediction.': 'మోడల్ అంచనా ఆధారంగా మాత్రమే '
                                                                           'పురుగుమందును పిచికారీ చేయవద్దు.',
        'Remove and destroy heavily infested plant parts or pest stages where practical and locally recommended.': 'సాధ్యమైనప్పుడు '
                                                                                                                   'మరియు '
                                                                                                                   'స్థానికంగా '
                                                                                                                   'సిఫార్సు '
                                                                                                                   'చేసినప్పుడు, '
                                                                                                                   'తీవ్రంగా '
                                                                                                                   'ప్రభావితమైన '
                                                                                                                   'మొక్క '
                                                                                                                   'భాగాలు '
                                                                                                                   'లేదా '
                                                                                                                   'పురుగు '
                                                                                                                   'దశలను '
                                                                                                                   'తొలగించి '
                                                                                                                   'నాశనం '
                                                                                                                   'చేయండి.',
        'Repeat scouting and assess whether pest incidence and damage are increasing.': 'మళ్లీ పొలాన్ని '
                                                                                        'పరిశీలించి పురుగుల '
                                                                                        'ఉనికి మరియు నష్టం '
                                                                                        'పెరుగుతున్నాయో '
                                                                                        'అంచనా వేయండి.',
        'Seek crop- and region-specific advice before treatment.': 'చికిత్సకు ముందు పంట మరియు ప్రాంతానికి '
                                                                   'అనుగుణమైన సలహా పొందండి.',
        'Maintain field sanitation and crop rotation where recommended.': 'సిఫార్సు చేసిన చోట పొల పరిశుభ్రత '
                                                                          'మరియు పంట మార్పిడిని పాటించండి.',
        'Conserve beneficial organisms and use integrated pest management.': 'ఉపయోగకరమైన జీవులను సంరక్షించి '
                                                                             'సమగ్ర పురుగు నిర్వహణను '
                                                                             'పాటించండి.',
        'Review the season’s pest records to improve future monitoring.': 'భవిష్యత్ పర్యవేక్షణను '
                                                                          'మెరుగుపరచడానికి ఈ సీజన్ పురుగు '
                                                                          'రికార్డులను సమీక్షించండి.',
        'Initial inspection': 'ప్రాథమిక పరిశీలన',
        'Follow-up inspection': 'తదుపరి పరిశీలన',
        'After management': 'నిర్వహణ తర్వాత',
        'Early crop stage': 'పంట ప్రారంభ దశ',
        'Active growth': 'చురుకైన పెరుగుదల దశ',
        'Low observed incidence': 'తక్కువ స్థాయిలో పురుగు ఉనికి గమనించబడింది',
        'Increasing incidence': 'పురుగు ఉనికి పెరుగుతోంది',
        'Orange-yellow leaf spots; raised structures may occur underneath.': 'ఆకులపై నారింజ-పసుపు మచ్చలు '
                                                                             'కనిపించవచ్చు; ఆకుల దిగువ '
                                                                             'భాగంలో ఉబ్బిన నిర్మాణాలు '
                                                                             'ఉండవచ్చు.',
        'Confirm diagnosis': 'వ్యాధి గుర్తింపును నిర్ధారించండి.',
        'seek local advice about alternate juniper/cedar hosts.': 'ప్రత్యామ్నాయ జునిపర్/సీడర్ ఆతిథ్య మొక్కల '
                                                                  'గురించి స్థానిక సలహా పొందండి.',
        'Inspect new foliage after wet weather.': 'తేమతో కూడిన వాతావరణం తర్వాత కొత్త ఆకులను పరిశీలించండి.',
        'Choose locally suitable resistant cultivars': 'స్థానిక పరిస్థితులకు అనువైన నిరోధక రకాలను ఎంచుకోండి.',
        'monitor during wet spring weather.': 'వసంతకాలంలో తేమ అధికంగా ఉన్నప్పుడు పర్యవేక్షించండి.',
        'Treatment and Monitoring Schedule': 'చికిత్స మరియు పర్యవేక్షణ షెడ్యూల్',
        'Immediate action': 'తక్షణ చర్య',
        'Initial assessment': 'ప్రాథమిక పరిశీలన',
        'Follow-up monitoring': 'తదుపరి పర్యవేక్షణ',
        'Follow the timing stated in the database guidance': 'డేటాబేస్ మార్గదర్శకంలో పేర్కొన్న సమయాన్ని '
                                                             'అనుసరించండి',
        'Ongoing prevention': 'నిరంతర నివారణ',
        'Ongoing crop management': 'నిరంతర పంట నిర్వహణ',
        'Use these thresholds as monitoring and decision-support references. They are not automatic instructions to apply pesticides.': 'ఈ '
                                                                                                                                        'పరిమితులను '
                                                                                                                                        'పర్యవేక్షణ '
                                                                                                                                        'మరియు '
                                                                                                                                        'నిర్ణయ '
                                                                                                                                        'సహాయక '
                                                                                                                                        'సూచనలుగా '
                                                                                                                                        'ఉపయోగించండి. '
                                                                                                                                        'ఇవి '
                                                                                                                                        'పురుగుమందులు '
                                                                                                                                        'వేయడానికి '
                                                                                                                                        'స్వయంచాలక '
                                                                                                                                        'ఆదేశాలు '
                                                                                                                                        'కావు.',
        'Monitoring Reference': 'పర్యవేక్షణ సూచన',
        'Crop Stage': 'పంట దశ',
        'Early to late tillering': 'ప్రారంభం నుంచి చివరి పిలకల దశ వరకు',
        'General field monitoring': 'సాధారణ పొల పర్యవేక్షణ',
        'Threshold': 'ఆర్థిక నష్ట పరిమితి',
        '1 gall per square metre or 10% silver shoots': 'చదరపు మీటరుకు 1 గాల్ లేదా 10% వెండి రెమ్మలు',
        '10% silver shoots': '10% వెండి రెమ్మలు',
        'Note': 'గమనిక',
        'This is a published monitoring threshold in the NIPHM rice IPM package. Confirm the appropriate regional and crop-stage recommendation before intervention.': 'ఇది '
                                                                                                                                                                       'NIPHM '
                                                                                                                                                                       'వరి '
                                                                                                                                                                       'సమగ్ర '
                                                                                                                                                                       'పురుగు '
                                                                                                                                                                       'నిర్వహణ '
                                                                                                                                                                       'ప్యాకేజీలో '
                                                                                                                                                                       'ప్రచురించిన '
                                                                                                                                                                       'పర్యవేక్షణ '
                                                                                                                                                                       'పరిమితి. '
                                                                                                                                                                       'చర్య '
                                                                                                                                                                       'తీసుకునే '
                                                                                                                                                                       'ముందు '
                                                                                                                                                                       'ప్రాంతం '
                                                                                                                                                                       'మరియు '
                                                                                                                                                                       'పంట '
                                                                                                                                                                       'దశకు '
                                                                                                                                                                       'తగిన '
                                                                                                                                                                       'సిఫార్సును '
                                                                                                                                                                       'నిర్ధారించండి.',
        'TNAU lists 10% silver shoots as an economic threshold. Thresholds may differ by region, crop stage and local guidance.': 'TNAU '
                                                                                                                                  '10% '
                                                                                                                                  'వెండి '
                                                                                                                                  'రెమ్మలను '
                                                                                                                                  'ఆర్థిక '
                                                                                                                                  'నష్ట '
                                                                                                                                  'పరిమితిగా '
                                                                                                                                  'పేర్కొంది. '
                                                                                                                                  'ప్రాంతం, '
                                                                                                                                  'పంట '
                                                                                                                                  'దశ '
                                                                                                                                  'మరియు '
                                                                                                                                  'స్థానిక '
                                                                                                                                  'మార్గదర్శకాల '
                                                                                                                                  'ఆధారంగా '
                                                                                                                                  'పరిమితులు '
                                                                                                                                  'మారవచ్చు.',
        'Monitoring Indicator': 'పర్యవేక్షణ సూచిక',
        'Early infestation': 'ప్రారంభ దశలో పురుగు ఉధృతి',
        'Increasing infestation': 'పెరుగుతున్న పురుగు ఉధృతి',
        'A small number of silver shoots or tubular galls in the field. Record the affected hills and continue monitoring.': 'పొలంలో '
                                                                                                                             'కొద్దిపాటి '
                                                                                                                             'వెండి '
                                                                                                                             'రెమ్మలు '
                                                                                                                             'లేదా '
                                                                                                                             'గొట్టంలాంటి '
                                                                                                                             'గాల్\u200cలు '
                                                                                                                             'కనిపించడం. '
                                                                                                                             'ప్రభావిత '
                                                                                                                             'దుబ్బులను '
                                                                                                                             'నమోదు '
                                                                                                                             'చేసి '
                                                                                                                             'పర్యవేక్షణ '
                                                                                                                             'కొనసాగించండి.',
        'Increasing numbers of silver shoots, affected tillers and patches of plants failing to produce normal panicles.': 'వెండి '
                                                                                                                           'రెమ్మలు '
                                                                                                                           'మరియు '
                                                                                                                           'ప్రభావిత '
                                                                                                                           'పిలకల '
                                                                                                                           'సంఖ్య '
                                                                                                                           'పెరగడం, '
                                                                                                                           'సాధారణ '
                                                                                                                           'కంకులు '
                                                                                                                           'ఏర్పరచని '
                                                                                                                           'మొక్కల '
                                                                                                                           'ప్రాంతాలు '
                                                                                                                           'కనిపించడం.',
        'No specific product has been verified for this pest and crop in the current database. Consult local agricultural extension guidance before selecting a product.': 'ప్రస్తుత '
                                                                                                                                                                           'డేటాబేస్\u200cలో '
                                                                                                                                                                           'ఈ '
                                                                                                                                                                           'పురుగు '
                                                                                                                                                                           'మరియు '
                                                                                                                                                                           'పంట '
                                                                                                                                                                           'కోసం '
                                                                                                                                                                           'నిర్దిష్ట '
                                                                                                                                                                           'ఉత్పత్తి '
                                                                                                                                                                           'ఏదీ '
                                                                                                                                                                           'ధృవీకరించబడలేదు. '
                                                                                                                                                                           'ఉత్పత్తిని '
                                                                                                                                                                           'ఎంచుకునే '
                                                                                                                                                                           'ముందు '
                                                                                                                                                                           'స్థానిక '
                                                                                                                                                                           'వ్యవసాయ '
                                                                                                                                                                           'విస్తరణ '
                                                                                                                                                                           'మార్గదర్శకాన్ని '
                                                                                                                                                                           'సంప్రదించండి.',
        'Cost information is not yet available. Prices will be added after local product and application costs are verified.': 'ఖర్చు '
                                                                                                                               'సమాచారం '
                                                                                                                               'ఇంకా '
                                                                                                                               'అందుబాటులో '
                                                                                                                               'లేదు. '
                                                                                                                               'స్థానిక '
                                                                                                                               'ఉత్పత్తి '
                                                                                                                               'మరియు '
                                                                                                                               'వినియోగ '
                                                                                                                               'ఖర్చులు '
                                                                                                                               'ధృవీకరించిన '
                                                                                                                               'తర్వాత '
                                                                                                                               'ధరలు '
                                                                                                                               'చేర్చబడతాయి.',
        'Cost information is not available.': 'ఖర్చు సమాచారం అందుబాటులో లేదు.',
        'Estimated range': 'అంచనా పరిధి',
        'Not available': 'అందుబాటులో లేదు',
        'Severity and Monitoring Guidance': 'తీవ్రత మరియు పర్యవేక్షణ మార్గదర్శకం',
        'Recommended Products': 'సిఫార్సు చేసిన ఉత్పత్తులు',
        'Estimated Treatment Cost': 'అంచనా చికిత్స ఖర్చు',
        'severity_monitoring': 'తీవ్రత మరియు పర్యవేక్షణ మార్గదర్శకం',
        'recommended_products': 'సిఫార్సు చేసిన ఉత్పత్తులు',
        'estimated_cost': 'అంచనా చికిత్స ఖర్చు',
        'threshold_intro': 'ఈ పరిమితులను పర్యవేక్షణ మరియు నిర్ణయ సహాయక సూచనలుగా మాత్రమే ఉపయోగించండి. ఇవి '
                           'పురుగుమందులు వేయడానికి స్వయంచాలక సూచనలు కావు.',
        'Never infer pesticide product, dose, mixing rate, spray interval, pre-harvest interval or re-entry interval from the classifier. Follow current local registration and product label, and consult a qualified agricultural extension officer.': 'వర్గీకరణ '
                                                                                                                                                                                                                                                         'నమూనా '
                                                                                                                                                                                                                                                         'ఆధారంగా '
                                                                                                                                                                                                                                                         'పురుగుమందు '
                                                                                                                                                                                                                                                         'ఉత్పత్తి, '
                                                                                                                                                                                                                                                         'మోతాదు, '
                                                                                                                                                                                                                                                         'కలపే '
                                                                                                                                                                                                                                                         'నిష్పత్తి, '
                                                                                                                                                                                                                                                         'పిచికారీ '
                                                                                                                                                                                                                                                         'మధ్య '
                                                                                                                                                                                                                                                         'వ్యవధి, '
                                                                                                                                                                                                                                                         'కోతకు '
                                                                                                                                                                                                                                                         'ముందు '
                                                                                                                                                                                                                                                         'వేచి '
                                                                                                                                                                                                                                                         'ఉండే '
                                                                                                                                                                                                                                                         'కాలం '
                                                                                                                                                                                                                                                         'లేదా '
                                                                                                                                                                                                                                                         'మళ్లీ '
                                                                                                                                                                                                                                                         'పొలంలోకి '
                                                                                                                                                                                                                                                         'ప్రవేశించే '
                                                                                                                                                                                                                                                         'వ్యవధిని '
                                                                                                                                                                                                                                                         'ఊహించవద్దు. '
                                                                                                                                                                                                                                                         'ప్రస్తుత '
                                                                                                                                                                                                                                                         'స్థానిక '
                                                                                                                                                                                                                                                         'నమోదు '
                                                                                                                                                                                                                                                         'మరియు '
                                                                                                                                                                                                                                                         'ఉత్పత్తి '
                                                                                                                                                                                                                                                         'లేబుల్\u200cను '
                                                                                                                                                                                                                                                         'అనుసరించి, '
                                                                                                                                                                                                                                                         'అర్హత '
                                                                                                                                                                                                                                                         'కలిగిన '
                                                                                                                                                                                                                                                         'వ్యవసాయ '
                                                                                                                                                                                                                                                         'విస్తరణ '
                                                                                                                                                                                                                                                         'అధికారిని '
                                                                                                                                                                                                                                                         'సంప్రదించండి.',
        'Higher Model Score - Confirm Identification': 'అధిక మోడల్ స్కోరు – గుర్తింపును నిర్ధారించండి',
        'The model gives a higher score to this disease prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'ఈ '
                                                                                                                                                                              'వ్యాధి '
                                                                                                                                                                              'అంచనాకు '
                                                                                                                                                                              'మోడల్ '
                                                                                                                                                                              'అధిక '
                                                                                                                                                                              'స్కోరు '
                                                                                                                                                                              'ఇచ్చింది. '
                                                                                                                                                                              'అయినప్పటికీ '
                                                                                                                                                                              'ఇది '
                                                                                                                                                                              'సరైన '
                                                                                                                                                                              'గుర్తింపుకు '
                                                                                                                                                                              'హామీ '
                                                                                                                                                                              'కాదు. '
                                                                                                                                                                              'చికిత్సను '
                                                                                                                                                                              'ఎంచుకునే '
                                                                                                                                                                              'ముందు '
                                                                                                                                                                              'ఫలితాన్ని '
                                                                                                                                                                              'నిర్ధారించండి.',
        "This score is the model's softmax output. It is not a calibrated probability or a guarantee that the prediction is correct.": 'ఈ '
                                                                                                                                       'స్కోరు '
                                                                                                                                       'మోడల్ '
                                                                                                                                       'యొక్క '
                                                                                                                                       'softmax '
                                                                                                                                       'అవుట్\u200cపుట్ '
                                                                                                                                       'మాత్రమే. '
                                                                                                                                       'ఇది '
                                                                                                                                       'ఖచ్చితమైన '
                                                                                                                                       'సంభావ్యత '
                                                                                                                                       'కాదు; '
                                                                                                                                       'అంచనా '
                                                                                                                                       'సరైనదనే '
                                                                                                                                       'హామీ '
                                                                                                                                       'కూడా '
                                                                                                                                       'కాదు.',
        'The AI model identified the following three highest-scoring pest classes from the uploaded image.': 'అప్\u200cలోడ్ '
                                                                                                             'చేసిన '
                                                                                                             'చిత్రంలో '
                                                                                                             'అత్యధిక '
                                                                                                             'స్కోర్లు '
                                                                                                             'పొందిన '
                                                                                                             'మూడు '
                                                                                                             'పురుగు '
                                                                                                             'వర్గాలను '
                                                                                                             'AI '
                                                                                                             'మోడల్ '
                                                                                                             'గుర్తించింది.',
        "These scores represent the model's relative prediction outputs. They are not calibrated probabilities or guarantees of correct identification. Confirm the pest before selecting a treatment.": 'ఈ '
                                                                                                                                                                                                         'స్కోర్లు '
                                                                                                                                                                                                         'మోడల్ '
                                                                                                                                                                                                         'అంచనాల '
                                                                                                                                                                                                         'సాపేక్ష '
                                                                                                                                                                                                         'విలువలను '
                                                                                                                                                                                                         'సూచిస్తాయి. '
                                                                                                                                                                                                         'ఇవి '
                                                                                                                                                                                                         'ఖచ్చితంగా '
                                                                                                                                                                                                         'సర్దుబాటు '
                                                                                                                                                                                                         'చేసిన '
                                                                                                                                                                                                         'సంభావ్యతలు '
                                                                                                                                                                                                         'కావు; '
                                                                                                                                                                                                         'సరైన '
                                                                                                                                                                                                         'గుర్తింపుకు '
                                                                                                                                                                                                         'హామీ '
                                                                                                                                                                                                         'కూడా '
                                                                                                                                                                                                         'కావు. '
                                                                                                                                                                                                         'చికిత్సను '
                                                                                                                                                                                                         'ఎంచుకునే '
                                                                                                                                                                                                         'ముందు '
                                                                                                                                                                                                         'పురుగును '
                                                                                                                                                                                                         'నిర్ధారించండి.',
        'The model gives a higher score to this pest prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'ఈ '
                                                                                                                                                                           'పురుగు '
                                                                                                                                                                           'అంచనాకు '
                                                                                                                                                                           'మోడల్ '
                                                                                                                                                                           'అధిక '
                                                                                                                                                                           'స్కోరు '
                                                                                                                                                                           'ఇచ్చింది. '
                                                                                                                                                                           'అయితే '
                                                                                                                                                                           'ఇది '
                                                                                                                                                                           'సరైన '
                                                                                                                                                                           'గుర్తింపుకు '
                                                                                                                                                                           'హామీ '
                                                                                                                                                                           'కాదు. '
                                                                                                                                                                           'చికిత్సను '
                                                                                                                                                                           'ఎంచుకునే '
                                                                                                                                                                           'ముందు '
                                                                                                                                                                           'ఫలితాన్ని '
                                                                                                                                                                           'నిర్ధారించండి.',
        'Top prediction score:': 'అత్యధిక అంచనా స్కోరు:',
        'Verified management information is available for Rice Gall Midge on Rice.': 'వరి పంటలో వరి గాల్ '
                                                                                     'మిడ్జ్ నిర్వహణకు '
                                                                                     'ధృవీకరించిన సమాచారం '
                                                                                     'అందుబాటులో ఉంది.',
        'The central leaf of an affected rice tiller develops into a hollow, tubular structure called a silver shoot or onion shoot.': 'ప్రభావిత '
                                                                                                                                       'వరి '
                                                                                                                                       'పిలకలోని '
                                                                                                                                       'మధ్య '
                                                                                                                                       'ఆకు '
                                                                                                                                       'వెండి '
                                                                                                                                       'రెమ్మ '
                                                                                                                                       'లేదా '
                                                                                                                                       'ఉల్లిపాయ '
                                                                                                                                       'రెమ్మగా '
                                                                                                                                       'పిలిచే '
                                                                                                                                       'బోలుగా '
                                                                                                                                       'ఉండే '
                                                                                                                                       'గొట్టంలాంటి '
                                                                                                                                       'నిర్మాణంగా '
                                                                                                                                       'మారుతుంది.',
        'The gall is usually pale green, whitish or silvery and resembles an onion leaf.': 'ఈ గాల్ సాధారణంగా '
                                                                                           'లేత ఆకుపచ్చ, '
                                                                                           'తెల్లటి లేదా '
                                                                                           'వెండి రంగులో '
                                                                                           'ఉండి ఉల్లిపాయ '
                                                                                           'ఆకును పోలి '
                                                                                           'ఉంటుంది.',
        'The maggot feeds near the growing point at the base of the rice shoot.': 'లార్వా వరి రెమ్మ '
                                                                                  'అడుగుభాగంలోని పెరుగుదల '
                                                                                  'ప్రాంతం దగ్గర ఆహారం '
                                                                                  'తీసుకుంటుంది.',
        'Affected tillers may become stunted and fail to produce normal panicles.': 'ప్రభావిత పిలకలు '
                                                                                    'ఎదుగుదలలో కుంటుపడి '
                                                                                    'సాధారణ కంకులను ఉత్పత్తి '
                                                                                    'చేయకపోవచ్చు.',
        'Infested plants may show excessive tillering and abnormal shoot growth.': 'బాధిత మొక్కల్లో అధిక '
                                                                                   'పిలకలు మరియు అసాధారణ '
                                                                                   'రెమ్మల పెరుగుదల '
                                                                                   'కనిపించవచ్చు.',
        'The symptoms can occur from the nursery stage through the vegetative growth stages.': 'నారు దశ '
                                                                                               'నుంచి మొక్కల '
                                                                                               'పెరుగుదల దశల '
                                                                                               'వరకు ఈ '
                                                                                               'లక్షణాలు '
                                                                                               'కనిపించవచ్చు.',
        'Rice Gall Midge (Orseolia oryzae) is a gall-forming insect pest. Its maggot feeds near the growing point of rice tillers and causes a hollow tubular gall known as a silver shoot or onion shoot. Affected tillers generally fail to produce normal panicles, reducing the number of productive tillers and potentially affecting yield.': 'వరి '
                                                                                                                                                                                                                                                                                                                                                    'గాల్ '
                                                                                                                                                                                                                                                                                                                                                    'మిడ్జ్ '
                                                                                                                                                                                                                                                                                                                                                    '(Orseolia '
                                                                                                                                                                                                                                                                                                                                                    'oryzae) '
                                                                                                                                                                                                                                                                                                                                                    'గాల్\u200cలను '
                                                                                                                                                                                                                                                                                                                                                    'ఏర్పరచే '
                                                                                                                                                                                                                                                                                                                                                    'పురుగు. '
                                                                                                                                                                                                                                                                                                                                                    'దీని '
                                                                                                                                                                                                                                                                                                                                                    'లార్వా '
                                                                                                                                                                                                                                                                                                                                                    'వరి '
                                                                                                                                                                                                                                                                                                                                                    'పిలకల '
                                                                                                                                                                                                                                                                                                                                                    'పెరుగుదల '
                                                                                                                                                                                                                                                                                                                                                    'ప్రాంతం '
                                                                                                                                                                                                                                                                                                                                                    'దగ్గర '
                                                                                                                                                                                                                                                                                                                                                    'ఆహారం '
                                                                                                                                                                                                                                                                                                                                                    'తీసుకుని '
                                                                                                                                                                                                                                                                                                                                                    'వెండి '
                                                                                                                                                                                                                                                                                                                                                    'రెమ్మ '
                                                                                                                                                                                                                                                                                                                                                    'లేదా '
                                                                                                                                                                                                                                                                                                                                                    'ఉల్లిపాయ '
                                                                                                                                                                                                                                                                                                                                                    'రెమ్మగా '
                                                                                                                                                                                                                                                                                                                                                    'పిలిచే '
                                                                                                                                                                                                                                                                                                                                                    'బోలుగా '
                                                                                                                                                                                                                                                                                                                                                    'ఉండే '
                                                                                                                                                                                                                                                                                                                                                    'గొట్టంలాంటి '
                                                                                                                                                                                                                                                                                                                                                    'గాల్\u200cను '
                                                                                                                                                                                                                                                                                                                                                    'ఏర్పరుస్తుంది. '
                                                                                                                                                                                                                                                                                                                                                    'ప్రభావిత '
                                                                                                                                                                                                                                                                                                                                                    'పిలకలు '
                                                                                                                                                                                                                                                                                                                                                    'సాధారణంగా '
                                                                                                                                                                                                                                                                                                                                                    'కంకులను '
                                                                                                                                                                                                                                                                                                                                                    'ఉత్పత్తి '
                                                                                                                                                                                                                                                                                                                                                    'చేయవు. '
                                                                                                                                                                                                                                                                                                                                                    'దీంతో '
                                                                                                                                                                                                                                                                                                                                                    'ఫలించే '
                                                                                                                                                                                                                                                                                                                                                    'పిలకల '
                                                                                                                                                                                                                                                                                                                                                    'సంఖ్య '
                                                                                                                                                                                                                                                                                                                                                    'తగ్గి '
                                                                                                                                                                                                                                                                                                                                                    'దిగుబడిపై '
                                                                                                                                                                                                                                                                                                                                                    'ప్రభావం '
                                                                                                                                                                                                                                                                                                                                                    'పడవచ్చు.',
        'Prefer timely or early planting according to the regional crop calendar.': 'ప్రాంతీయ పంట క్యాలెండర్ '
                                                                                    'ప్రకారం సరైన సమయంలో '
                                                                                    'లేదా ముందస్తుగా నాట్లు '
                                                                                    'వేయండి.',
        'Avoid unnecessarily delayed transplanting in areas prone to gall midge.': 'గాల్ మిడ్జ్ సమస్య '
                                                                                   'ఎక్కువగా ఉండే '
                                                                                   'ప్రాంతాల్లో అనవసరంగా '
                                                                                   'ఆలస్యంగా నాట్లు '
                                                                                   'వేయవద్దు.',
        'Harvest the crop and plough the field promptly after harvest where recommended.': 'సిఫార్సు చేసిన '
                                                                                           'చోట పంట కోత '
                                                                                           'పూర్తయ్యాక '
                                                                                           'త్వరగా పొలాన్ని '
                                                                                           'దున్నండి.',
        'Remove alternate grass hosts and wild rice around the field where practical and recommended.': 'సాధ్యమైనప్పుడు '
                                                                                                        'మరియు '
                                                                                                        'సిఫార్సు '
                                                                                                        'చేసినప్పుడు '
                                                                                                        'పొలం '
                                                                                                        'చుట్టూ '
                                                                                                        'ఉండే '
                                                                                                        'ప్రత్యామ్నాయ '
                                                                                                        'గడ్డి '
                                                                                                        'ఆతిథేయ '
                                                                                                        'మొక్కలు, '
                                                                                                        'అడవి '
                                                                                                        'వరిని '
                                                                                                        'తొలగించండి.',
        'Avoid staggered planting across neighbouring fields where coordinated planting is feasible.': 'సమిష్టిగా '
                                                                                                       'నాట్లు '
                                                                                                       'వేయడం '
                                                                                                       'సాధ్యమైన '
                                                                                                       'చోట '
                                                                                                       'పొరుగు '
                                                                                                       'పొలాల్లో '
                                                                                                       'వేర్వేరు '
                                                                                                       'సమయాల్లో '
                                                                                                       'నాట్లు '
                                                                                                       'వేయడాన్ని '
                                                                                                       'నివారించండి.',
        'Apply balanced fertilizers, including potash, according to soil testing and local recommendations.': 'నేల '
                                                                                                              'పరీక్ష '
                                                                                                              'మరియు '
                                                                                                              'స్థానిక '
                                                                                                              'సిఫార్సుల '
                                                                                                              'ప్రకారం '
                                                                                                              'పొటాష్\u200cతో '
                                                                                                              'సహా '
                                                                                                              'సమతుల్య '
                                                                                                              'ఎరువులను '
                                                                                                              'వేయండి.',
        'Use light traps to monitor adult midge activity; do not treat trap catches alone as proof that chemical intervention is required.': 'పెద్ద '
                                                                                                                                             'పురుగుల '
                                                                                                                                             'కదలికను '
                                                                                                                                             'పర్యవేక్షించడానికి '
                                                                                                                                             'లైట్ '
                                                                                                                                             'ట్రాప్\u200cలను '
                                                                                                                                             'ఉపయోగించండి. '
                                                                                                                                             'ట్రాప్\u200cలో '
                                                                                                                                             'పురుగులు '
                                                                                                                                             'చిక్కినంత '
                                                                                                                                             'మాత్రాన '
                                                                                                                                             'రసాయన '
                                                                                                                                             'చికిత్స '
                                                                                                                                             'అవసరమని '
                                                                                                                                             'భావించవద్దు.',
        'Conserve Platygaster oryzae, an important parasitoid associated with rice gall midge.': 'వరి గాల్ '
                                                                                                 'మిడ్జ్\u200cకు '
                                                                                                 'సంబంధించిన '
                                                                                                 'ముఖ్యమైన '
                                                                                                 'పరాన్నజీవి '
                                                                                                 'Platygaster '
                                                                                                 'oryzae ను '
                                                                                                 'సంరక్షించండి.',
        'Where locally recommended, use parasitized galls containing Platygaster oryzae for biological management.': 'స్థానికంగా '
                                                                                                                     'సిఫార్సు '
                                                                                                                     'చేసినప్పుడు, '
                                                                                                                     'Platygaster '
                                                                                                                     'oryzae '
                                                                                                                     'కలిగిన '
                                                                                                                     'పరాన్నజీవి '
                                                                                                                     'గాల్\u200cలను '
                                                                                                                     'జీవ '
                                                                                                                     'నియంత్రణకు '
                                                                                                                     'ఉపయోగించండి.',
        'Conserve other naturally occurring parasitoid wasps that attack gall midge stages.': 'గాల్ మిడ్జ్ '
                                                                                              'వివిధ దశలపై '
                                                                                              'దాడి చేసే సహజ '
                                                                                              'పరాన్నజీవి '
                                                                                              'కందిరీగలను '
                                                                                              'కూడా '
                                                                                              'సంరక్షించండి.',
        'Protect spider predators such as Tetragnatha and Argiope in the rice ecosystem.': 'వరి పర్యావరణ '
                                                                                           'వ్యవస్థలో '
                                                                                           'Tetragnatha '
                                                                                           'మరియు Argiope '
                                                                                           'వంటి సాలీడు '
                                                                                           'మాంసాహారులను '
                                                                                           'కాపాడండి.',
        'Avoid unnecessary broad-spectrum insecticide applications that may harm beneficial organisms.': 'ఉపయోగకరమైన '
                                                                                                         'జీవులకు '
                                                                                                         'హాని '
                                                                                                         'కలిగించే '
                                                                                                         'విస్తృత-ప్రభావ '
                                                                                                         'పురుగుమందులను '
                                                                                                         'అనవసరంగా '
                                                                                                         'వాడవద్దు.',
        'Consult local agricultural extension personnel before arranging parasitoid releases.': 'పరాన్నజీవులను '
                                                                                                'విడుదల చేసే '
                                                                                                'ముందు '
                                                                                                'స్థానిక '
                                                                                                'వ్యవసాయ '
                                                                                                'విస్తరణ '
                                                                                                'అధికారులను '
                                                                                                'సంప్రదించండి.',
        'Prioritize resistant varieties, timely planting, field sanitation and natural-enemy conservation as non-chemical IPM measures.': 'రసాయనేతర '
                                                                                                                                          'సమగ్ర '
                                                                                                                                          'పురుగు '
                                                                                                                                          'నిర్వహణలో '
                                                                                                                                          'భాగంగా '
                                                                                                                                          'నిరోధక '
                                                                                                                                          'రకాలు, '
                                                                                                                                          'సరైన '
                                                                                                                                          'సమయంలో '
                                                                                                                                          'నాట్లు, '
                                                                                                                                          'పొల '
                                                                                                                                          'పరిశుభ్రత '
                                                                                                                                          'మరియు '
                                                                                                                                          'సహజ '
                                                                                                                                          'శత్రువుల '
                                                                                                                                          'సంరక్షణకు '
                                                                                                                                          'ప్రాధాన్యత '
                                                                                                                                          'ఇవ్వండి.',
        'Use locally validated organic rice production practices and approved inputs where applicable.': 'స్థానికంగా '
                                                                                                         'ధృవీకరించిన '
                                                                                                         'సేంద్రియ '
                                                                                                         'వరి '
                                                                                                         'సాగు '
                                                                                                         'పద్ధతులు '
                                                                                                         'మరియు '
                                                                                                         'వర్తించే '
                                                                                                         'ఆమోదిత '
                                                                                                         'ఇన్\u200cపుట్\u200cలను '
                                                                                                         'ఉపయోగించండి.',
        'Do not assume that a general neem or botanical preparation will control larvae protected inside the gall.': 'గాల్ '
                                                                                                                     'లోపల '
                                                                                                                     'రక్షణ '
                                                                                                                     'పొందుతున్న '
                                                                                                                     'లార్వాలను '
                                                                                                                     'సాధారణ '
                                                                                                                     'వేప '
                                                                                                                     'లేదా '
                                                                                                                     'మొక్కల '
                                                                                                                     'ఆధారిత '
                                                                                                                     'తయారీలు '
                                                                                                                     'నియంత్రిస్తాయని '
                                                                                                                     'అనుకోకండి.',
        'No species-specific organic spray dose is included because a suitable verified recommendation has not been established in this database.': 'ఈ '
                                                                                                                                                    'డేటాబేస్\u200cలో '
                                                                                                                                                    'తగిన '
                                                                                                                                                    'ధృవీకరించిన '
                                                                                                                                                    'సిఫార్సు '
                                                                                                                                                    'లేనందున '
                                                                                                                                                    'ఈ '
                                                                                                                                                    'పురుగుకు '
                                                                                                                                                    'ప్రత్యేకమైన '
                                                                                                                                                    'సేంద్రియ '
                                                                                                                                                    'పిచికారీ '
                                                                                                                                                    'మోతాదు '
                                                                                                                                                    'ఇవ్వబడలేదు.',
        'Chemical intervention should be considered only after confirming gall midge infestation and assessing the affected crop stage.': 'గాల్ '
                                                                                                                                          'మిడ్జ్ '
                                                                                                                                          'బారిన '
                                                                                                                                          'పడినట్లు '
                                                                                                                                          'నిర్ధారించి, '
                                                                                                                                          'ప్రభావిత '
                                                                                                                                          'పంట '
                                                                                                                                          'దశను '
                                                                                                                                          'అంచనా '
                                                                                                                                          'వేసిన '
                                                                                                                                          'తర్వాత '
                                                                                                                                          'మాత్రమే '
                                                                                                                                          'రసాయన '
                                                                                                                                          'చర్యను '
                                                                                                                                          'పరిగణించాలి.',
        'Use the locally applicable economic threshold and seek advice from an agricultural extension officer.': 'స్థానికంగా '
                                                                                                                 'వర్తించే '
                                                                                                                 'ఆర్థిక '
                                                                                                                 'నష్ట '
                                                                                                                 'పరిమితిని '
                                                                                                                 'అనుసరించి '
                                                                                                                 'వ్యవసాయ '
                                                                                                                 'విస్తరణ '
                                                                                                                 'అధికారిని '
                                                                                                                 'సంప్రదించండి.',
        'Select only products currently registered in India for the rice crop and the specific pest.': 'వరి '
                                                                                                       'పంట '
                                                                                                       'మరియు '
                                                                                                       'ఈ '
                                                                                                       'నిర్దిష్ట '
                                                                                                       'పురుగు '
                                                                                                       'కోసం '
                                                                                                       'భారతదేశంలో '
                                                                                                       'ప్రస్తుతం '
                                                                                                       'నమోదు '
                                                                                                       'చేయబడిన '
                                                                                                       'ఉత్పత్తులను '
                                                                                                       'మాత్రమే '
                                                                                                       'ఎంచుకోండి.',
        'Check current CIBRC registration and the approved product label before considering any pesticide.': 'ఏ '
                                                                                                             'పురుగుమందునైనా '
                                                                                                             'పరిగణించే '
                                                                                                             'ముందు '
                                                                                                             'ప్రస్తుత '
                                                                                                             'CIBRC '
                                                                                                             'నమోదు '
                                                                                                             'మరియు '
                                                                                                             'ఆమోదిత '
                                                                                                             'ఉత్పత్తి '
                                                                                                             'లేబుల్\u200cను '
                                                                                                             'తనిఖీ '
                                                                                                             'చేయండి.',
        'Follow the approved label for application method, dose, protective equipment and waiting period.': 'వాడే '
                                                                                                            'విధానం, '
                                                                                                            'మోతాదు, '
                                                                                                            'రక్షణ '
                                                                                                            'పరికరాలు '
                                                                                                            'మరియు '
                                                                                                            'వేచి '
                                                                                                            'ఉండాల్సిన '
                                                                                                            'వ్యవధి '
                                                                                                            'కోసం '
                                                                                                            'ఆమోదిత '
                                                                                                            'లేబుల్\u200cను '
                                                                                                            'అనుసరించండి.',
        'Do not use an old recommendation from an agricultural webpage as proof that a pesticide is currently registered.': 'వ్యవసాయ '
                                                                                                                            'వెబ్\u200cపేజీలోని '
                                                                                                                            'పాత '
                                                                                                                            'సిఫార్సును '
                                                                                                                            'పురుగుమందు '
                                                                                                                            'ప్రస్తుతం '
                                                                                                                            'నమోదై '
                                                                                                                            'ఉందనే '
                                                                                                                            'ఆధారంగా '
                                                                                                                            'ఉపయోగించవద్దు.',
        'Do not apply pesticides solely because the image classification model predicts rice gall midge.': 'చిత్ర '
                                                                                                           'వర్గీకరణ '
                                                                                                           'మోడల్ '
                                                                                                           'వరి '
                                                                                                           'గాల్ '
                                                                                                           'మిడ్జ్ '
                                                                                                           'అని '
                                                                                                           'అంచనా '
                                                                                                           'వేసిందనే '
                                                                                                           'కారణంతో '
                                                                                                           'మాత్రమే '
                                                                                                           'పురుగుమందులు '
                                                                                                           'వేయవద్దు.',
        'Continue inspecting rice hills for silver shoots and tubular galls. Record the percentage of affected tillers and compare it with the locally applicable economic threshold. Monitor crop growth and natural enemies. Consult agricultural extension personnel before deciding on chemical intervention.': 'వరి '
                                                                                                                                                                                                                                                                                                                    'దుబ్బుల్లో '
                                                                                                                                                                                                                                                                                                                    'వెండి '
                                                                                                                                                                                                                                                                                                                    'రెమ్మలు '
                                                                                                                                                                                                                                                                                                                    'మరియు '
                                                                                                                                                                                                                                                                                                                    'గొట్టంలాంటి '
                                                                                                                                                                                                                                                                                                                    'గాల్\u200cల '
                                                                                                                                                                                                                                                                                                                    'కోసం '
                                                                                                                                                                                                                                                                                                                    'పరిశీలన '
                                                                                                                                                                                                                                                                                                                    'కొనసాగించండి. '
                                                                                                                                                                                                                                                                                                                    'ప్రభావిత '
                                                                                                                                                                                                                                                                                                                    'పిలకల '
                                                                                                                                                                                                                                                                                                                    'శాతాన్ని '
                                                                                                                                                                                                                                                                                                                    'నమోదు '
                                                                                                                                                                                                                                                                                                                    'చేసి '
                                                                                                                                                                                                                                                                                                                    'స్థానిక '
                                                                                                                                                                                                                                                                                                                    'ఆర్థిక '
                                                                                                                                                                                                                                                                                                                    'నష్ట '
                                                                                                                                                                                                                                                                                                                    'పరిమితితో '
                                                                                                                                                                                                                                                                                                                    'పోల్చండి. '
                                                                                                                                                                                                                                                                                                                    'పంట '
                                                                                                                                                                                                                                                                                                                    'పెరుగుదల '
                                                                                                                                                                                                                                                                                                                    'మరియు '
                                                                                                                                                                                                                                                                                                                    'సహజ '
                                                                                                                                                                                                                                                                                                                    'శత్రువులను '
                                                                                                                                                                                                                                                                                                                    'పర్యవేక్షించండి. '
                                                                                                                                                                                                                                                                                                                    'రసాయన '
                                                                                                                                                                                                                                                                                                                    'చర్య '
                                                                                                                                                                                                                                                                                                                    'నిర్ణయించే '
                                                                                                                                                                                                                                                                                                                    'ముందు '
                                                                                                                                                                                                                                                                                                                    'వ్యవసాయ '
                                                                                                                                                                                                                                                                                                                    'విస్తరణ '
                                                                                                                                                                                                                                                                                                                    'అధికారులను '
                                                                                                                                                                                                                                                                                                                    'సంప్రదించండి.',
        'Follow the actions and inspection stages recorded in the verified pest recommendation database.': 'ధృవీకరించిన '
                                                                                                           'పురుగు '
                                                                                                           'సిఫార్సుల '
                                                                                                           'డేటాబేస్\u200cలో '
                                                                                                           'నమోదు '
                                                                                                           'చేసిన '
                                                                                                           'చర్యలు '
                                                                                                           'మరియు '
                                                                                                           'పరిశీలన '
                                                                                                           'దశలను '
                                                                                                           'అనుసరించండి.',
        'Inspect the rice nursery and field for abnormal central leaves.': 'వరి నారుమడి మరియు పొలంలో '
                                                                           'అసాధారణమైన మధ్య ఆకుల కోసం '
                                                                           'పరిశీలించండి.',
        'Look for hollow tubular silver shoots or onion-like galls.': 'బోలుగా ఉండే గొట్టంలాంటి వెండి రెమ్మలు '
                                                                      'లేదా ఉల్లిపాయ ఆకారపు గాల్\u200cల కోసం '
                                                                      'చూడండి.',
        'Check whether affected tillers are failing to produce normal leaves or panicles.': 'ప్రభావిత పిలకలు '
                                                                                            'సాధారణ ఆకులు '
                                                                                            'లేదా కంకులను '
                                                                                            'ఉత్పత్తి '
                                                                                            'చేయడంలో '
                                                                                            'విఫలమవుతున్నాయో '
                                                                                            'పరిశీలించండి.',
        'Record the number of affected hills and silver shoots in representative field areas.': 'ప్రతినిధి '
                                                                                                'పొల '
                                                                                                'ప్రాంతాల్లో '
                                                                                                'ప్రభావిత '
                                                                                                'దుబ్బులు '
                                                                                                'మరియు వెండి '
                                                                                                'రెమ్మల '
                                                                                                'సంఖ్యను '
                                                                                                'నమోదు '
                                                                                                'చేయండి.',
        'Check the crop growth stage and note the locations of affected patches.': 'పంట పెరుగుదల దశను '
                                                                                   'పరిశీలించి ప్రభావిత '
                                                                                   'ప్రాంతాల స్థానాలను నమోదు '
                                                                                   'చేయండి.',
        'Confirm the symptoms with a local agricultural expert if identification is uncertain.': 'గుర్తింపుపై '
                                                                                                 'సందేహం '
                                                                                                 'ఉంటే '
                                                                                                 'స్థానిక '
                                                                                                 'వ్యవసాయ '
                                                                                                 'నిపుణుడితో '
                                                                                                 'లక్షణాలను '
                                                                                                 'నిర్ధారించండి.',
        'Continue field monitoring and record the percentage of affected tillers or silver shoots.': 'పొల '
                                                                                                     'పర్యవేక్షణ '
                                                                                                     'కొనసాగించి '
                                                                                                     'ప్రభావిత '
                                                                                                     'పిలకలు '
                                                                                                     'లేదా '
                                                                                                     'వెండి '
                                                                                                     'రెమ్మల '
                                                                                                     'శాతాన్ని '
                                                                                                     'నమోదు '
                                                                                                     'చేయండి.',
        'Compare observations with the locally applicable gall midge economic threshold.': 'పరిశీలన ఫలితాలను '
                                                                                           'స్థానికంగా '
                                                                                           'వర్తించే గాల్ '
                                                                                           'మిడ్జ్ ఆర్థిక '
                                                                                           'నష్ట పరిమితితో '
                                                                                           'పోల్చండి.',
        'Remove and manage affected plant material only as advised by local crop protection guidance.': 'స్థానిక '
                                                                                                        'పంట '
                                                                                                        'రక్షణ '
                                                                                                        'మార్గదర్శకం '
                                                                                                        'సూచించిన '
                                                                                                        'విధంగానే '
                                                                                                        'ప్రభావిత '
                                                                                                        'మొక్క '
                                                                                                        'భాగాలను '
                                                                                                        'తొలగించి '
                                                                                                        'నిర్వహించండి.',
        'Monitor adult activity using suitable light traps.': 'తగిన లైట్ ట్రాప్\u200cలను ఉపయోగించి పెద్ద '
                                                              'పురుగుల కదలికను పర్యవేక్షించండి.',
        'Conserve naturally occurring parasitoids and predators.': 'సహజంగా ఉండే పరాన్నజీవులు మరియు మాంసాహార '
                                                                   'జీవులను సంరక్షించండి.',
        'Review fertilizer and water management practices.': 'ఎరువులు మరియు నీటి నిర్వహణ పద్ధతులను '
                                                             'సమీక్షించండి.',
        'Seek extension advice if infestation continues to increase.': 'పురుగు బారినపడటం పెరుగుతూనే ఉంటే '
                                                                       'వ్యవసాయ విస్తరణ అధికారుల సలహా '
                                                                       'పొందండి.',
        'Choose locally recommended resistant or tolerant rice varieties for subsequent seasons.': 'తదుపరి '
                                                                                                   'సీజన్ల '
                                                                                                   'కోసం '
                                                                                                   'స్థానికంగా '
                                                                                                   'సిఫార్సు '
                                                                                                   'చేసిన '
                                                                                                   'నిరోధక '
                                                                                                   'లేదా '
                                                                                                   'తట్టుకునే '
                                                                                                   'వరి '
                                                                                                   'రకాలను '
                                                                                                   'ఎంచుకోండి.',
        'Follow timely planting and transplanting schedules.': 'నాట్లు మరియు మార్పిడి నాట్లకు సరైన సమయ '
                                                               'పట్టికను అనుసరించండి.',
        'Avoid staggered planting where coordinated planting is possible.': 'సమిష్టిగా నాట్లు వేయడం సాధ్యమైన '
                                                                            'చోట వేర్వేరు సమయాల్లో నాట్లు '
                                                                            'వేయడాన్ని నివారించండి.',
        'Remove alternate grass hosts and wild rice around fields where practical.': 'సాధ్యమైన చోట పొలాల '
                                                                                     'చుట్టూ ఉన్న '
                                                                                     'ప్రత్యామ్నాయ గడ్డి '
                                                                                     'ఆతిథేయ మొక్కలు మరియు '
                                                                                     'అడవి వరిని తొలగించండి.',
        'Plough promptly after harvest when recommended by local IPM guidance.': 'స్థానిక సమగ్ర పురుగు '
                                                                                 'నిర్వహణ మార్గదర్శకం '
                                                                                 'సిఫార్సు చేసినప్పుడు కోత '
                                                                                 'తర్వాత త్వరగా దున్నండి.',
        'Maintain balanced fertilizer application based on soil and crop requirements.': 'నేల మరియు పంట '
                                                                                         'అవసరాల ఆధారంగా '
                                                                                         'సమతుల్య ఎరువుల '
                                                                                         'వినియోగాన్ని '
                                                                                         'కొనసాగించండి.',
        'Continue integrated pest management and seasonal monitoring.': 'సమగ్ర పురుగు నిర్వహణ మరియు '
                                                                        'సీజన్\u200c వారీ పర్యవేక్షణను '
                                                                        'కొనసాగించండి.',
        'Inspect young rice plants for abnormal central leaves, swelling near the shoot base and early silver shoot symptoms.': 'చిన్న '
                                                                                                                                'వరి '
                                                                                                                                'మొక్కల్లో '
                                                                                                                                'అసాధారణ '
                                                                                                                                'మధ్య '
                                                                                                                                'ఆకులు, '
                                                                                                                                'రెమ్మ '
                                                                                                                                'అడుగుభాగంలో '
                                                                                                                                'వాపు '
                                                                                                                                'మరియు '
                                                                                                                                'ప్రారంభ '
                                                                                                                                'వెండి '
                                                                                                                                'రెమ్మ '
                                                                                                                                'లక్షణాల '
                                                                                                                                'కోసం '
                                                                                                                                'పరిశీలించండి.',
        'Inspect representative hills for tubular galls. Record silver shoots and calculate the percentage of affected tillers.': 'ప్రతినిధి '
                                                                                                                                  'దుబ్బుల్లో '
                                                                                                                                  'గొట్టంలాంటి '
                                                                                                                                  'గాల్\u200cల '
                                                                                                                                  'కోసం '
                                                                                                                                  'పరిశీలించండి. '
                                                                                                                                  'వెండి '
                                                                                                                                  'రెమ్మలను '
                                                                                                                                  'నమోదు '
                                                                                                                                  'చేసి '
                                                                                                                                  'ప్రభావిత '
                                                                                                                                  'పిలకల '
                                                                                                                                  'శాతాన్ని '
                                                                                                                                  'లెక్కించండి.',
        'Reinspect the field for newly appearing silver shoots, record affected areas and assess crop development. Remember that an already formed gall does not become a normal productive tiller.': 'కొత్తగా '
                                                                                                                                                                                                      'కనిపించే '
                                                                                                                                                                                                      'వెండి '
                                                                                                                                                                                                      'రెమ్మల '
                                                                                                                                                                                                      'కోసం '
                                                                                                                                                                                                      'పొలాన్ని '
                                                                                                                                                                                                      'మళ్లీ '
                                                                                                                                                                                                      'పరిశీలించి, '
                                                                                                                                                                                                      'ప్రభావిత '
                                                                                                                                                                                                      'ప్రాంతాలను '
                                                                                                                                                                                                      'నమోదు '
                                                                                                                                                                                                      'చేసి '
                                                                                                                                                                                                      'పంట '
                                                                                                                                                                                                      'అభివృద్ధిని '
                                                                                                                                                                                                      'అంచనా '
                                                                                                                                                                                                      'వేయండి. '
                                                                                                                                                                                                      'ఇప్పటికే '
                                                                                                                                                                                                      'ఏర్పడిన '
                                                                                                                                                                                                      'గాల్ '
                                                                                                                                                                                                      'సాధారణంగా '
                                                                                                                                                                                                      'దిగుబడినిచ్చే '
                                                                                                                                                                                                      'పిలకగా '
                                                                                                                                                                                                      'మారదని '
                                                                                                                                                                                                      'గుర్తుంచుకోండి.',
        'Brand information below is mapped to the detected rice pest. Manufacturer product information and online seller prices are reference data, not a substitute for the current container label or local agricultural advice.': 'క్రింది '
                                                                                                                                                                                                                                     'బ్రాండ్ '
                                                                                                                                                                                                                                     'సమాచారం '
                                                                                                                                                                                                                                     'గుర్తించిన '
                                                                                                                                                                                                                                     'వరి '
                                                                                                                                                                                                                                     'పురుగుకు '
                                                                                                                                                                                                                                     'అనుసంధానించబడింది. '
                                                                                                                                                                                                                                     'తయారీదారు '
                                                                                                                                                                                                                                     'వివరాలు '
                                                                                                                                                                                                                                     'మరియు '
                                                                                                                                                                                                                                     'ఆన్\u200cలైన్ '
                                                                                                                                                                                                                                     'విక్రేత '
                                                                                                                                                                                                                                     'ధరలు '
                                                                                                                                                                                                                                     'సూచన '
                                                                                                                                                                                                                                     'సమాచారం '
                                                                                                                                                                                                                                     'మాత్రమే; '
                                                                                                                                                                                                                                     'ఇవి '
                                                                                                                                                                                                                                     'ప్రస్తుత '
                                                                                                                                                                                                                                     'ప్యాక్ '
                                                                                                                                                                                                                                     'లేబుల్ '
                                                                                                                                                                                                                                     'లేదా '
                                                                                                                                                                                                                                     'స్థానిక '
                                                                                                                                                                                                                                     'వ్యవసాయ '
                                                                                                                                                                                                                                     'సలహాకు '
                                                                                                                                                                                                                                     'ప్రత్యామ్నాయం '
                                                                                                                                                                                                                                     'కావు.',
        "Enter your field area and select a product. The calculator displays the manufacturer's published dose range where available. Pack cost is estimated only when matching pack prices are present in the database.": 'మీ '
                                                                                                                                                                                                                           'పొలం '
                                                                                                                                                                                                                           'విస్తీర్ణాన్ని '
                                                                                                                                                                                                                           'నమోదు '
                                                                                                                                                                                                                           'చేసి '
                                                                                                                                                                                                                           'ఉత్పత్తిని '
                                                                                                                                                                                                                           'ఎంచుకోండి. '
                                                                                                                                                                                                                           'అందుబాటులో '
                                                                                                                                                                                                                           'ఉన్నప్పుడు '
                                                                                                                                                                                                                           'కాలిక్యులేటర్ '
                                                                                                                                                                                                                           'తయారీదారు '
                                                                                                                                                                                                                           'ప్రచురించిన '
                                                                                                                                                                                                                           'మోతాదు '
                                                                                                                                                                                                                           'పరిధిని '
                                                                                                                                                                                                                           'చూపిస్తుంది. '
                                                                                                                                                                                                                           'సరిపోలే '
                                                                                                                                                                                                                           'ప్యాక్ '
                                                                                                                                                                                                                           'ధరలు '
                                                                                                                                                                                                                           'డేటాబేస్\u200cలో '
                                                                                                                                                                                                                           'ఉన్నప్పుడే '
                                                                                                                                                                                                                           'ప్యాక్ '
                                                                                                                                                                                                                           'ఖర్చు '
                                                                                                                                                                                                                           'అంచనా '
                                                                                                                                                                                                                           'వేయబడుతుంది.',
        'Online seller prices are indicative snapshots, not MRP or guaranteed local prices. Confirm the current product label, registration, price and local suitability before purchase or application. Do not apply a pesticide based only on an AI prediction.': 'ఆన్\u200cలైన్ '
                                                                                                                                                                                                                                                                    'విక్రేత '
                                                                                                                                                                                                                                                                    'ధరలు '
                                                                                                                                                                                                                                                                    'సూచనాత్మక '
                                                                                                                                                                                                                                                                    'ధరల '
                                                                                                                                                                                                                                                                    'వివరాలు '
                                                                                                                                                                                                                                                                    'మాత్రమే; '
                                                                                                                                                                                                                                                                    'ఇవి '
                                                                                                                                                                                                                                                                    'MRP '
                                                                                                                                                                                                                                                                    'లేదా '
                                                                                                                                                                                                                                                                    'స్థానికంగా '
                                                                                                                                                                                                                                                                    'ఖచ్చితంగా '
                                                                                                                                                                                                                                                                    'లభించే '
                                                                                                                                                                                                                                                                    'ధరలు '
                                                                                                                                                                                                                                                                    'కావు. '
                                                                                                                                                                                                                                                                    'కొనుగోలు '
                                                                                                                                                                                                                                                                    'లేదా '
                                                                                                                                                                                                                                                                    'వినియోగానికి '
                                                                                                                                                                                                                                                                    'ముందు '
                                                                                                                                                                                                                                                                    'ప్రస్తుత '
                                                                                                                                                                                                                                                                    'ఉత్పత్తి '
                                                                                                                                                                                                                                                                    'లేబుల్, '
                                                                                                                                                                                                                                                                    'నమోదు, '
                                                                                                                                                                                                                                                                    'ధర '
                                                                                                                                                                                                                                                                    'మరియు '
                                                                                                                                                                                                                                                                    'స్థానిక '
                                                                                                                                                                                                                                                                    'అనుకూలతను '
                                                                                                                                                                                                                                                                    'నిర్ధారించండి. '
                                                                                                                                                                                                                                                                    'AI '
                                                                                                                                                                                                                                                                    'అంచనా '
                                                                                                                                                                                                                                                                    'ఆధారంగా '
                                                                                                                                                                                                                                                                    'మాత్రమే '
                                                                                                                                                                                                                                                                    'పురుగుమందు '
                                                                                                                                                                                                                                                                    'వేయవద్దు.',
        'These generic entries are historical CIBRC references dated 01-02-2023. They do not establish current approval or a brand-specific label dose. Do not use them as current application instructions.': 'ఈ '
                                                                                                                                                                                                               'సాధారణ '
                                                                                                                                                                                                               'ఎంట్రీలు '
                                                                                                                                                                                                               '01-02-2023 '
                                                                                                                                                                                                               'తేదీకి '
                                                                                                                                                                                                               'చెందిన '
                                                                                                                                                                                                               'చారిత్రక '
                                                                                                                                                                                                               'CIBRC '
                                                                                                                                                                                                               'సూచనలు. '
                                                                                                                                                                                                               'ఇవి '
                                                                                                                                                                                                               'ప్రస్తుత '
                                                                                                                                                                                                               'ఆమోదాన్ని '
                                                                                                                                                                                                               'లేదా '
                                                                                                                                                                                                               'బ్రాండ్-ప్రత్యేక '
                                                                                                                                                                                                               'లేబుల్ '
                                                                                                                                                                                                               'మోతాదును '
                                                                                                                                                                                                               'నిర్ధారించవు. '
                                                                                                                                                                                                               'వీటిని '
                                                                                                                                                                                                               'ప్రస్తుత '
                                                                                                                                                                                                               'వినియోగ '
                                                                                                                                                                                                               'సూచనలుగా '
                                                                                                                                                                                                               'ఉపయోగించవద్దు.',
        'Pack sizes and prices are not yet available for this brand.': 'ఈ బ్రాండ్\u200cకు సంబంధించిన ప్యాక్ '
                                                                       'పరిమాణాలు మరియు ధరలు ఇంకా అందుబాటులో '
                                                                       'లేవు.',
        "Do not substitute Fax prices for Fisto. Confirm Fisto's own pack sizes and local price.": 'Fisto '
                                                                                                   'కోసం Fax '
                                                                                                   'ధరలను '
                                                                                                   'ప్రత్యామ్నాయంగా '
                                                                                                   'ఉపయోగించవద్దు. '
                                                                                                   'Fisto '
                                                                                                   'యొక్క '
                                                                                                   'స్వంత '
                                                                                                   'ప్యాక్ '
                                                                                                   'పరిమాణాలు '
                                                                                                   'మరియు '
                                                                                                   'స్థానిక '
                                                                                                   'ధరను '
                                                                                                   'నిర్ధారించండి.',
        'Grow locally recommended resistant or tolerant rice varieties.': 'స్థానికంగా సిఫార్సు చేసిన నిరోధక '
                                                                          'లేదా తెగుళ్లను తట్టుకునే వరి '
                                                                          'రకాలను సాగు చేయండి.',
        'Avoid staggered planting where coordinated planting is feasible.': 'సమిష్టిగా నాట్లు వేయడం సాధ్యమైన '
                                                                            'చోట వేర్వేరు సమయాల్లో నాట్లు '
                                                                            'వేయడాన్ని నివారించండి.',
        'Remove alternate grass hosts and wild rice where practical.': 'సాధ్యమైన చోట ప్రత్యామ్నాయ గడ్డి '
                                                                       'ఆతిథేయ మొక్కలు మరియు అడవి వరిని '
                                                                       'తొలగించండి.',
        'Maintain field sanitation after harvest.': 'పంట కోత తర్వాత పొలాన్ని పరిశుభ్రంగా ఉంచండి.',
        'Apply balanced fertilizers according to soil testing and local recommendations.': 'నేల పరీక్ష మరియు '
                                                                                           'స్థానిక '
                                                                                           'సిఫార్సుల '
                                                                                           'ప్రకారం సమతుల్య '
                                                                                           'ఎరువులను వేయండి.',
        'Conserve natural parasitoids and predators.': 'సహజ పరాన్నజీవులు మరియు మాంసాహార జీవులను '
                                                       'సంరక్షించండి.',
        'Monitor rice fields regularly, especially during vulnerable vegetative stages.': 'ముఖ్యంగా '
                                                                                          'సున్నితమైన వృద్ధి '
                                                                                          'దశల్లో వరి '
                                                                                          'పొలాలను క్రమం '
                                                                                          'తప్పకుండా '
                                                                                          'పర్యవేక్షించండి.',
        'Short-term action': 'స్వల్పకాలిక చర్య',
        'Follow-up management': 'తదుపరి నిర్వహణ',
        'Long-term action': 'దీర్ఘకాలిక చర్య',
        'Nursery and early crop inspection': 'నారుమడి మరియు ప్రారంభ పంట పరిశీలన',
        'As specified in the inspection guidance': 'పరిశీలన మార్గదర్శకంలో పేర్కొన్న విధంగా',
        'Regular vegetative-stage monitoring': 'వృక్ష వృద్ధి దశలో క్రమమైన పర్యవేక్షణ',
        'Use only if the current product container label confirms the crop-pest use, dose and safety directions. Online prices vary by seller and location.': 'ప్రస్తుత '
                                                                                                                                                              'ఉత్పత్తి '
                                                                                                                                                              'ప్యాక్ '
                                                                                                                                                              'లేబుల్\u200cలో '
                                                                                                                                                              'పంట-పురుగు '
                                                                                                                                                              'వినియోగం, '
                                                                                                                                                              'మోతాదు '
                                                                                                                                                              'మరియు '
                                                                                                                                                              'భద్రతా '
                                                                                                                                                              'సూచనలు '
                                                                                                                                                              'నిర్ధారించబడితే '
                                                                                                                                                              'మాత్రమే '
                                                                                                                                                              'ఉపయోగించండి. '
                                                                                                                                                              'ఆన్\u200cలైన్ '
                                                                                                                                                              'ధరలు '
                                                                                                                                                              'విక్రేత '
                                                                                                                                                              'మరియు '
                                                                                                                                                              'ప్రాంతాన్ని '
                                                                                                                                                              'బట్టి '
                                                                                                                                                              'మారుతాయి.',
        'Example: 2.5': 'ఉదాహరణ: 2.5',
        'Maximum published rate (conservative pack estimate)': 'ప్రచురించిన గరిష్ఠ మోతాదు (జాగ్రత్తపూర్వక '
                                                               'ప్యాక్ అంచనా)',
        'Historical Generic References (For Traceability)': 'చారిత్రక సాధారణ సూచనలు (రికార్డు కోసం)',
        'Active ingredient: Carbosulfan': 'క్రియాశీల పదార్థం: Carbosulfan',
        'Formulation: 6% GR': 'ఫార్ములేషన్: 6% GR',
        'Historical reference dose: 16,700 g formulation/ha (2023 reference)': 'చారిత్రక సూచన మోతాదు: 16,700 '
                                                                               'g formulation/ha (2023 సూచన)',
        'Active ingredient: Fipronil': 'క్రియాశీల పదార్థం: Fipronil',
        'Formulation: 5% SC': 'ఫార్ములేషన్: 5% SC',
        'Historical reference dose: 1000–1500 ml formulation/ha (2023 reference)': 'చారిత్రక సూచన మోతాదు: '
                                                                                   '1000–1500 ml '
                                                                                   'formulation/ha (2023 '
                                                                                   'సూచన)',
        'Reference: View source': 'మూలం: వివరాలు చూడండి',
        'Cultural': 'సాగు పద్ధతుల ద్వారా నిర్వహణ',
        'Biological': 'జీవ నియంత్రణ',
        'Organic': 'సేంద్రియ నిర్వహణ',
        'Chemical': 'రసాయన నిర్వహణ'},
 'hi': {'Fungal disease': 'फफूंद जनित रोग',
        'Bacterial disease': 'जीवाणु जनित रोग',
        'Viral disease': 'विषाणु जनित रोग',
        'Oomycete disease': 'ऊमाइसीट रोग',
        'Healthy / no disease detected': 'स्वस्थ / कोई रोग नहीं मिला',
        'No disease indicated by classifier': 'वर्गीकरण मॉडल ने किसी रोग का संकेत नहीं दिया',
        'No clear disease symptoms identified by the image classifier.': 'छवि वर्गीकरण मॉडल को रोग के स्पष्ट '
                                                                         'लक्षण नहीं मिले।',
        'Continue routine monitoring': 'नियमित निगरानी जारी रखें।',
        'Continue orchard monitoring': 'बाग की निगरानी जारी रखें।',
        'Continue field scouting': 'खेत का नियमित निरीक्षण जारी रखें।',
        'Maintain balanced fertilizer application.': 'संतुलित उर्वरक का उपयोग बनाए रखें।',
        'Use clean planting material': 'स्वच्छ रोपण सामग्री का उपयोग करें।',
        'Use locally recommended resistant or tolerant rice varieties.': 'स्थानीय रूप से अनुशंसित प्रतिरोधी '
                                                                         'या सहनशील धान की किस्मों का उपयोग '
                                                                         'करें।',
        'Avoid excessive nitrogen fertilizer application.': 'अधिक नाइट्रोजन उर्वरक के उपयोग से बचें।',
        'Conserve beneficial insects and natural enemies.': 'लाभकारी कीटों और प्राकृतिक शत्रुओं का संरक्षण '
                                                            'करें।',
        'Inspect representative plants and confirm the pest in the field.': 'कुछ प्रतिनिधि पौधों का निरीक्षण '
                                                                            'करें और खेत में कीट की पहचान की '
                                                                            'पुष्टि करें।',
        'Record crop stage, affected plants and visible damage.': 'फसल की अवस्था, प्रभावित पौधों और दिखाई '
                                                                  'देने वाली क्षति को दर्ज करें।',
        'Avoid pesticide application based only on the model prediction.': 'केवल मॉडल के अनुमान के आधार पर '
                                                                           'कीटनाशक का छिड़काव न करें।',
        'Remove and destroy heavily infested plant parts or pest stages where practical and locally recommended.': 'जहाँ '
                                                                                                                   'व्यावहारिक '
                                                                                                                   'और '
                                                                                                                   'स्थानीय '
                                                                                                                   'रूप '
                                                                                                                   'से '
                                                                                                                   'अनुशंसित '
                                                                                                                   'हो, '
                                                                                                                   'अधिक '
                                                                                                                   'प्रभावित '
                                                                                                                   'पौधों '
                                                                                                                   'के '
                                                                                                                   'भागों '
                                                                                                                   'या '
                                                                                                                   'कीट '
                                                                                                                   'अवस्थाओं '
                                                                                                                   'को '
                                                                                                                   'हटाकर '
                                                                                                                   'नष्ट '
                                                                                                                   'करें।',
        'Repeat scouting and assess whether pest incidence and damage are increasing.': 'दोबारा खेत का '
                                                                                        'निरीक्षण करें और '
                                                                                        'देखें कि कीटों की '
                                                                                        'संख्या तथा क्षति '
                                                                                        'बढ़ रही है या नहीं।',
        'Seek crop- and region-specific advice before treatment.': 'उपचार से पहले फसल और क्षेत्र के अनुसार '
                                                                   'सलाह लें।',
        'Maintain field sanitation and crop rotation where recommended.': 'जहाँ अनुशंसित हो, खेत की स्वच्छता '
                                                                          'और फसल चक्र बनाए रखें।',
        'Conserve beneficial organisms and use integrated pest management.': 'लाभकारी जीवों का संरक्षण करें '
                                                                             'और एकीकृत कीट प्रबंधन अपनाएँ।',
        'Review the season’s pest records to improve future monitoring.': 'भविष्य की निगरानी बेहतर बनाने के '
                                                                          'लिए इस मौसम के कीट रिकॉर्ड की '
                                                                          'समीक्षा करें।',
        'Initial inspection': 'प्रारंभिक निरीक्षण',
        'Follow-up inspection': 'अनुवर्ती निरीक्षण',
        'After management': 'प्रबंधन के बाद',
        'Early crop stage': 'फसल की प्रारंभिक अवस्था',
        'Active growth': 'सक्रिय वृद्धि अवस्था',
        'Low observed incidence': 'कम कीट प्रकोप देखा गया',
        'Increasing incidence': 'कीट प्रकोप बढ़ रहा है',
        'Orange-yellow leaf spots; raised structures may occur underneath.': 'पत्तियों पर नारंगी-पीले धब्बे '
                                                                             'दिखाई दे सकते हैं; नीचे की ओर '
                                                                             'उभरी संरचनाएँ हो सकती हैं।',
        'Confirm diagnosis': 'रोग की पहचान की पुष्टि करें।',
        'seek local advice about alternate juniper/cedar hosts.': 'वैकल्पिक जुनिपर/सीडर मेज़बान पौधों के '
                                                                  'बारे में स्थानीय सलाह लें।',
        'Inspect new foliage after wet weather.': 'नम मौसम के बाद नई पत्तियों की जाँच करें।',
        'Choose locally suitable resistant cultivars': 'स्थानीय परिस्थितियों के अनुकूल प्रतिरोधी किस्में '
                                                       'चुनें।',
        'monitor during wet spring weather.': 'वसंत के नम मौसम में निगरानी करें।',
        'Treatment and Monitoring Schedule': 'उपचार और निगरानी कार्यक्रम',
        'Immediate action': 'तत्काल कार्रवाई',
        'Initial assessment': 'प्रारंभिक जाँच',
        'Follow-up monitoring': 'अनुवर्ती निगरानी',
        'Follow the timing stated in the database guidance': 'डेटाबेस मार्गदर्शन में दिए गए समय का पालन करें',
        'Ongoing prevention': 'निरंतर रोकथाम',
        'Ongoing crop management': 'निरंतर फसल प्रबंधन',
        'Never infer pesticide product, dose, mixing rate, spray interval, pre-harvest interval or re-entry interval from the classifier. Follow current local registration and product label, and consult a qualified agricultural extension officer.': 'वर्गीकरण '
                                                                                                                                                                                                                                                         'मॉडल '
                                                                                                                                                                                                                                                         'के '
                                                                                                                                                                                                                                                         'आधार '
                                                                                                                                                                                                                                                         'पर '
                                                                                                                                                                                                                                                         'कीटनाशक '
                                                                                                                                                                                                                                                         'उत्पाद, '
                                                                                                                                                                                                                                                         'मात्रा, '
                                                                                                                                                                                                                                                         'मिश्रण '
                                                                                                                                                                                                                                                         'अनुपात, '
                                                                                                                                                                                                                                                         'छिड़काव '
                                                                                                                                                                                                                                                         'अंतराल, '
                                                                                                                                                                                                                                                         'कटाई-पूर्व '
                                                                                                                                                                                                                                                         'प्रतीक्षा '
                                                                                                                                                                                                                                                         'अवधि '
                                                                                                                                                                                                                                                         'या '
                                                                                                                                                                                                                                                         'पुनः '
                                                                                                                                                                                                                                                         'प्रवेश '
                                                                                                                                                                                                                                                         'अवधि '
                                                                                                                                                                                                                                                         'का '
                                                                                                                                                                                                                                                         'अनुमान '
                                                                                                                                                                                                                                                         'न '
                                                                                                                                                                                                                                                         'लगाएँ। '
                                                                                                                                                                                                                                                         'वर्तमान '
                                                                                                                                                                                                                                                         'स्थानीय '
                                                                                                                                                                                                                                                         'पंजीकरण '
                                                                                                                                                                                                                                                         'और '
                                                                                                                                                                                                                                                         'उत्पाद '
                                                                                                                                                                                                                                                         'लेबल '
                                                                                                                                                                                                                                                         'का '
                                                                                                                                                                                                                                                         'पालन '
                                                                                                                                                                                                                                                         'करें '
                                                                                                                                                                                                                                                         'तथा '
                                                                                                                                                                                                                                                         'योग्य '
                                                                                                                                                                                                                                                         'कृषि '
                                                                                                                                                                                                                                                         'विस्तार '
                                                                                                                                                                                                                                                         'अधिकारी '
                                                                                                                                                                                                                                                         'से '
                                                                                                                                                                                                                                                         'सलाह '
                                                                                                                                                                                                                                                         'लें।',
        'Higher Model Score - Confirm Identification': 'उच्च मॉडल स्कोर – पहचान की पुष्टि करें',
        'The model gives a higher score to this disease prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'मॉडल '
                                                                                                                                                                              'ने '
                                                                                                                                                                              'इस '
                                                                                                                                                                              'रोग '
                                                                                                                                                                              'अनुमान '
                                                                                                                                                                              'को '
                                                                                                                                                                              'अधिक '
                                                                                                                                                                              'स्कोर '
                                                                                                                                                                              'दिया '
                                                                                                                                                                              'है। '
                                                                                                                                                                              'फिर '
                                                                                                                                                                              'भी '
                                                                                                                                                                              'यह '
                                                                                                                                                                              'सही '
                                                                                                                                                                              'पहचान '
                                                                                                                                                                              'की '
                                                                                                                                                                              'गारंटी '
                                                                                                                                                                              'नहीं '
                                                                                                                                                                              'है। '
                                                                                                                                                                              'उपचार '
                                                                                                                                                                              'चुनने '
                                                                                                                                                                              'से '
                                                                                                                                                                              'पहले '
                                                                                                                                                                              'परिणाम '
                                                                                                                                                                              'की '
                                                                                                                                                                              'पुष्टि '
                                                                                                                                                                              'करें।'},
 'ta': {'Fungal disease': 'பூஞ்சை நோய்',
        'Bacterial disease': 'பாக்டீரியா நோய்',
        'Viral disease': 'வைரஸ் நோய்',
        'Oomycete disease': 'ஊமைசீட் நோய்',
        'Healthy / no disease detected': 'ஆரோக்கியமானது / நோய் கண்டறியப்படவில்லை',
        'No disease indicated by classifier': 'வகைப்படுத்தி எந்த நோயையும் குறிப்பிடவில்லை',
        'No clear disease symptoms identified by the image classifier.': 'பட வகைப்படுத்தி தெளிவான நோய் '
                                                                         'அறிகுறிகளைக் கண்டறியவில்லை.',
        'Continue routine monitoring': 'வழக்கமான கண்காணிப்பைத் தொடரவும்.',
        'Continue orchard monitoring': 'தோட்டக் கண்காணிப்பைத் தொடரவும்.',
        'Continue field scouting': 'வயலைத் தொடர்ந்து ஆய்வு செய்யவும்.',
        'Maintain balanced fertilizer application.': 'சமநிலையான உரப் பயன்பாட்டைப் பராமரிக்கவும்.',
        'Use clean planting material': 'சுத்தமான நடவு பொருட்களைப் பயன்படுத்தவும்.',
        'Use locally recommended resistant or tolerant rice varieties.': 'உள்ளூரில் பரிந்துரைக்கப்படும் '
                                                                         'எதிர்ப்புத் திறன் அல்லது தாங்கும் '
                                                                         'திறன் கொண்ட நெல் வகைகளைப் '
                                                                         'பயன்படுத்தவும்.',
        'Avoid excessive nitrogen fertilizer application.': 'அதிகப்படியான நைட்ரஜன் உரப் பயன்பாட்டைத் '
                                                            'தவிர்க்கவும்.',
        'Conserve beneficial insects and natural enemies.': 'நன்மை பயக்கும் பூச்சிகள் மற்றும் இயற்கை '
                                                            'எதிரிகளைப் பாதுகாக்கவும்.',
        'Inspect representative plants and confirm the pest in the field.': 'மாதிரி தாவரங்களை ஆய்வு செய்து '
                                                                            'வயலில் பூச்சியின் அடையாளத்தை '
                                                                            'உறுதிப்படுத்தவும்.',
        'Record crop stage, affected plants and visible damage.': 'பயிர் நிலை, பாதிக்கப்பட்ட தாவரங்கள் '
                                                                  'மற்றும் காணக்கூடிய சேதத்தைப் பதிவு '
                                                                  'செய்யவும்.',
        'Avoid pesticide application based only on the model prediction.': 'மாதிரியின் கணிப்பை மட்டும் '
                                                                           'அடிப்படையாகக் கொண்டு '
                                                                           'பூச்சிக்கொல்லி தெளிக்க வேண்டாம்.',
        'Remove and destroy heavily infested plant parts or pest stages where practical and locally recommended.': 'சாத்தியமானதும் '
                                                                                                                   'உள்ளூரில் '
                                                                                                                   'பரிந்துரைக்கப்பட்டதும் '
                                                                                                                   'என்றால், '
                                                                                                                   'கடுமையாகப் '
                                                                                                                   'பாதிக்கப்பட்ட '
                                                                                                                   'தாவரப் '
                                                                                                                   'பகுதிகள் '
                                                                                                                   'அல்லது '
                                                                                                                   'பூச்சி '
                                                                                                                   'நிலைகளை '
                                                                                                                   'அகற்றி '
                                                                                                                   'அழிக்கவும்.',
        'Repeat scouting and assess whether pest incidence and damage are increasing.': 'மீண்டும் வயலை ஆய்வு '
                                                                                        'செய்து பூச்சி '
                                                                                        'தாக்கமும் சேதமும் '
                                                                                        'அதிகரிக்கிறதா என '
                                                                                        'மதிப்பிடவும்.',
        'Seek crop- and region-specific advice before treatment.': 'சிகிச்சைக்கு முன் பயிர் மற்றும் '
                                                                   'பகுதிக்கேற்ற ஆலோசனையைப் பெறவும்.',
        'Maintain field sanitation and crop rotation where recommended.': 'பரிந்துரைக்கப்பட்ட இடங்களில் வயல் '
                                                                          'தூய்மை மற்றும் பயிர் சுழற்சியைப் '
                                                                          'பின்பற்றவும்.',
        'Conserve beneficial organisms and use integrated pest management.': 'நன்மை பயக்கும் உயிரினங்களைப் '
                                                                             'பாதுகாத்து ஒருங்கிணைந்த பூச்சி '
                                                                             'மேலாண்மையைப் பயன்படுத்தவும்.',
        'Review the season’s pest records to improve future monitoring.': 'எதிர்காலக் கண்காணிப்பை மேம்படுத்த '
                                                                          'இந்தப் பருவத்தின் பூச்சிப் '
                                                                          'பதிவுகளைப் பரிசீலிக்கவும்.',
        'Initial inspection': 'ஆரம்ப ஆய்வு',
        'Follow-up inspection': 'தொடர் ஆய்வு',
        'After management': 'மேலாண்மைக்குப் பிறகு',
        'Early crop stage': 'பயிரின் ஆரம்ப நிலை',
        'Active growth': 'செயலில் வளரும் நிலை',
        'Low observed incidence': 'குறைந்த அளவு தாக்கம் காணப்படுகிறது',
        'Increasing incidence': 'தாக்கம் அதிகரித்து வருகிறது',
        'Orange-yellow leaf spots; raised structures may occur underneath.': 'இலைகளில் ஆரஞ்சு-மஞ்சள் '
                                                                             'புள்ளிகள் தோன்றலாம்; இலைகளின் '
                                                                             'அடிப்பகுதியில் வீங்கிய '
                                                                             'அமைப்புகள் இருக்கலாம்.',
        'Confirm diagnosis': 'நோய் அடையாளத்தை உறுதிப்படுத்தவும்.',
        'seek local advice about alternate juniper/cedar hosts.': 'மாற்று ஜூனிபர்/சீடர் தாவரங்கள் குறித்து '
                                                                  'உள்ளூர் ஆலோசனையைப் பெறவும்.',
        'Inspect new foliage after wet weather.': 'ஈரமான வானிலைக்குப் பிறகு புதிய இலைகளை ஆய்வு செய்யவும்.',
        'Choose locally suitable resistant cultivars': 'உள்ளூர் சூழலுக்கு ஏற்ற எதிர்ப்புத் திறன் கொண்ட '
                                                       'ரகங்களைத் தேர்ந்தெடுக்கவும்.',
        'monitor during wet spring weather.': 'ஈரமான வசந்த காலநிலையில் கண்காணிக்கவும்.',
        'Treatment and Monitoring Schedule': 'சிகிச்சை மற்றும் கண்காணிப்பு அட்டவணை',
        'Immediate action': 'உடனடி நடவடிக்கை',
        'Initial assessment': 'ஆரம்ப மதிப்பீடு',
        'Follow-up monitoring': 'தொடர் கண்காணிப்பு',
        'Follow the timing stated in the database guidance': 'தரவுத்தள வழிகாட்டுதலில் குறிப்பிடப்பட்ட '
                                                             'நேரத்தைப் பின்பற்றவும்',
        'Ongoing prevention': 'தொடர்ச்சியான தடுப்பு',
        'Ongoing crop management': 'தொடர்ச்சியான பயிர் மேலாண்மை',
        'Never infer pesticide product, dose, mixing rate, spray interval, pre-harvest interval or re-entry interval from the classifier. Follow current local registration and product label, and consult a qualified agricultural extension officer.': 'வகைப்படுத்தி '
                                                                                                                                                                                                                                                         'முடிவை '
                                                                                                                                                                                                                                                         'மட்டும் '
                                                                                                                                                                                                                                                         'கொண்டு '
                                                                                                                                                                                                                                                         'பூச்சிக்கொல்லி '
                                                                                                                                                                                                                                                         'தயாரிப்பு, '
                                                                                                                                                                                                                                                         'அளவு, '
                                                                                                                                                                                                                                                         'கலவை '
                                                                                                                                                                                                                                                         'விகிதம், '
                                                                                                                                                                                                                                                         'தெளிப்பு '
                                                                                                                                                                                                                                                         'இடைவெளி, '
                                                                                                                                                                                                                                                         'அறுவடைக்கு '
                                                                                                                                                                                                                                                         'முந்தைய '
                                                                                                                                                                                                                                                         'காத்திருப்பு '
                                                                                                                                                                                                                                                         'காலம் '
                                                                                                                                                                                                                                                         'அல்லது '
                                                                                                                                                                                                                                                         'மீள் '
                                                                                                                                                                                                                                                         'நுழைவு '
                                                                                                                                                                                                                                                         'இடைவெளியை '
                                                                                                                                                                                                                                                         'ஊகிக்க '
                                                                                                                                                                                                                                                         'வேண்டாம். '
                                                                                                                                                                                                                                                         'தற்போதைய '
                                                                                                                                                                                                                                                         'உள்ளூர் '
                                                                                                                                                                                                                                                         'பதிவு '
                                                                                                                                                                                                                                                         'மற்றும் '
                                                                                                                                                                                                                                                         'தயாரிப்பு '
                                                                                                                                                                                                                                                         'லேபிளைப் '
                                                                                                                                                                                                                                                         'பின்பற்றி, '
                                                                                                                                                                                                                                                         'தகுதியான '
                                                                                                                                                                                                                                                         'வேளாண் '
                                                                                                                                                                                                                                                         'விரிவாக்க '
                                                                                                                                                                                                                                                         'அலுவலரிடம் '
                                                                                                                                                                                                                                                         'ஆலோசனை '
                                                                                                                                                                                                                                                         'பெறவும்.',
        'Higher Model Score - Confirm Identification': 'அதிக மாதிரி மதிப்பெண் – அடையாளத்தை உறுதிப்படுத்தவும்',
        'The model gives a higher score to this disease prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'இந்த '
                                                                                                                                                                              'நோய் '
                                                                                                                                                                              'கணிப்பிற்கு '
                                                                                                                                                                              'மாதிரி '
                                                                                                                                                                              'அதிக '
                                                                                                                                                                              'மதிப்பெண் '
                                                                                                                                                                              'வழங்குகிறது. '
                                                                                                                                                                              'இருப்பினும் '
                                                                                                                                                                              'இது '
                                                                                                                                                                              'சரியான '
                                                                                                                                                                              'அடையாளத்திற்கான '
                                                                                                                                                                              'உத்தரவாதம் '
                                                                                                                                                                              'அல்ல. '
                                                                                                                                                                              'சிகிச்சையைத் '
                                                                                                                                                                              'தேர்ந்தெடுக்கும் '
                                                                                                                                                                              'முன் '
                                                                                                                                                                              'முடிவை '
                                                                                                                                                                              'உறுதிப்படுத்தவும்.'}}

PROTECTED_KEYS = {
    "status", "schedule_type", "currency", "url", "source", "sources",
    "scientific_name", "likely_cause", "active_ingredient", "formulation",
    "product_name", "brand", "manufacturer", "last_verified", "id",
    "minimum", "maximum", "price", "dose", "dose_range", "registration",
}


def translate_recommendation(value, language="en", key=None):
    """Return a translated copy of nested recommendation data where reviewed.

    Exact phrase matching is deliberately conservative. Unknown sentences are
    retained in English rather than guessed or automatically machine-translated.
    """
    if language == "en" or language not in PHRASES:
        return deepcopy(value)

    if isinstance(value, dict):
        translated = {}
        for child_key, child_value in value.items():
            translated[child_key] = translate_recommendation(
                child_value, language, key=child_key
            )
        return translated

    if isinstance(value, list):
        return [translate_recommendation(item, language, key=key) for item in value]

    if isinstance(value, str):
        if key and key.casefold() in PROTECTED_KEYS:
            return value
        return PHRASES[language].get(value, value)

    return value


def translation_coverage(value, language="en"):
    """Return (translated_count, untranslated_count) for QA diagnostics."""
    if language == "en" or language not in PHRASES:
        return 0, 0
    translated = untranslated = 0

    def walk(item, key=None):
        nonlocal translated, untranslated
        if isinstance(item, dict):
            for k, v in item.items():
                walk(v, k)
        elif isinstance(item, list):
            for v in item:
                walk(v, key)
        elif isinstance(item, str) and not (key and key.casefold() in PROTECTED_KEYS):
            if item in PHRASES[language]:
                translated += 1
            elif item.strip():
                untranslated += 1

    walk(value)
    return translated, untranslated


# Hindi translations added for the current pest-result output.
PHRASES.setdefault('hi', {}).update({"This score is the model's softmax output. It is not a calibrated probability or a guarantee that the prediction is correct.": 'यह स्कोर मॉडल का सॉफ्टमैक्स आउटपुट है। यह कैलिब्रेट की गई संभावना नहीं है और न ही इस बात की गारंटी है कि अनुमान सही है।', 'The AI model identified the following three highest-scoring pest classes from the uploaded image.': 'AI मॉडल ने अपलोड की गई छवि से सबसे अधिक स्कोर वाली निम्नलिखित तीन कीट श्रेणियों की पहचान की है।', "These scores represent the model's relative prediction outputs. They are not calibrated probabilities or guarantees of correct identification. Confirm the pest before selecting a treatment.": 'ये स्कोर मॉडल के सापेक्ष अनुमान दर्शाते हैं। ये कैलिब्रेट की गई संभावनाएँ नहीं हैं और सही पहचान की गारंटी भी नहीं देते। उपचार चुनने से पहले कीट की पहचान की पुष्टि करें।', 'The model gives a higher score to this pest prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'मॉडल ने इस कीट के अनुमान को अधिक स्कोर दिया है। फिर भी, इससे सही पहचान की गारंटी नहीं मिलती। उपचार चुनने से पहले परिणाम की पुष्टि करें।', 'The model has identified a possible pest, but uncertainty remains. Check the alternative predictions and confirm the identification before treatment.': 'मॉडल ने संभावित कीट की पहचान की है, लेकिन अभी भी अनिश्चितता बनी हुई है। उपचार से पहले अन्य संभावित अनुमानों की जाँच करें और कीट की पहचान की पुष्टि करें।', 'The model score is below the configured reliability threshold. Reference information is displayed below for review, but the pest identification should be confirmed before taking action.': 'मॉडल का स्कोर निर्धारित विश्वसनीयता सीमा से कम है। समीक्षा के लिए नीचे संदर्भ जानकारी दी गई है, लेकिन कोई कार्रवाई करने से पहले कीट की पहचान की पुष्टि करें।', 'Verified management information is available for White Backed Plant Hopper on Rice.': 'धान की फसल में व्हाइट-बैक्ड प्लांट हॉपर के प्रबंधन की सत्यापित जानकारी उपलब्ध है।', 'Reference Information – Verify Before Use': 'संदर्भ जानकारी – उपयोग से पहले पुष्टि करें', 'The details below are shown because reference information exists in the database. They are not necessarily verified for the selected crop or this particular image. Confirm the pest and consult a local agricultural expert before applying any treatment.': 'नीचे दिए गए विवरण डेटाबेस में संदर्भ जानकारी उपलब्ध होने के कारण दिखाए गए हैं। जरूरी नहीं कि ये चुनी गई फसल या इस विशेष छवि के लिए सत्यापित हों। कोई भी उपचार करने से पहले कीट की पुष्टि करें और स्थानीय कृषि विशेषज्ञ से सलाह लें।', 'The model score is low. Treat the identification as uncertain and do not select a pesticide based only on this result.': 'मॉडल का स्कोर कम है। इस पहचान को अनिश्चित मानें और केवल इस परिणाम के आधार पर कीटनाशक न चुनें।', 'Nymphs and adults are generally found feeding near the base of rice tillers.': 'निम्फ और वयस्क कीट आमतौर पर धान के पौधों के तनों के आधार के पास भोजन करते पाए जाते हैं।', 'The insects suck sap from rice plants, causing weakening and stunted growth.': 'ये कीट धान के पौधों का रस चूसते हैं, जिससे पौधे कमजोर हो जाते हैं और उनकी वृद्धि रुक जाती है।', 'Affected leaves may turn yellow and gradually dry from the tips.': 'प्रभावित पत्तियाँ पीली पड़ सकती हैं और धीरे-धीरे उनके सिरे से सूखने लगती हैं।', 'Heavy infestation can produce hopper burn, with irregular patches of drying plants.': 'अधिक प्रकोप होने पर हॉपर बर्न हो सकता है, जिसमें पौधों के सूखने के अनियमित धब्बे दिखाई देते हैं।', 'Severe infestation may cause extensive crop damage and plant death.': 'गंभीर प्रकोप से फसल को व्यापक नुकसान हो सकता है और पौधे मर भी सकते हैं।', 'The insect can transmit certain rice viral diseases, including rice grassy stunt and rice ragged stunt-associated diseases.': 'यह कीट राइस ग्रासी स्टंट और राइस रैग्ड स्टंट से संबंधित रोगों सहित कुछ विषाणुजनित रोगों को फैला सकता है।', 'White Backed Plant Hopper (Sogatella furcifera) is a sap-sucking pest of rice. Nymphs and adults feed near the base of tillers, causing stunted growth, yellowing and drying. Severe infestation may cause hopper burn and significant crop damage. It can also transmit rice viral diseases.': 'व्हाइट-बैक्ड प्लांट हॉपर (Sogatella furcifera) धान का रस चूसने वाला कीट है। निम्फ और वयस्क कीट तनों के आधार के पास भोजन करते हैं, जिससे पौधों की वृद्धि रुक सकती है, पत्तियाँ पीली पड़ सकती हैं और सूख सकती हैं। गंभीर प्रकोप से हॉपर बर्न और फसल को काफी नुकसान हो सकता है। यह धान के विषाणुजनित रोग भी फैला सकता है।', 'Cultural': 'कृषि-सांस्कृतिक उपाय', 'Biological': 'जैविक नियंत्रण', 'Organic': 'जैविक/प्राकृतिक उपाय', 'Chemical': 'रासायनिक नियंत्रण', 'Avoid excessive application of nitrogen fertilizers.': 'नाइट्रोजन उर्वरकों का अत्यधिक उपयोग न करें।', 'Apply nitrogen in balanced and split doses according to local recommendations.': 'स्थानीय सिफारिशों के अनुसार नाइट्रोजन उर्वरक संतुलित मात्रा में और विभाजित खुराकों में दें।', 'Maintain suitable plant spacing and avoid excessively dense planting.': 'पौधों के बीच उचित दूरी रखें और बहुत घनी रोपाई से बचें।', 'Use intermittent drainage where suitable and recommended for the rice field.': 'जहाँ उपयुक्त और अनुशंसित हो, वहाँ धान के खेत में बीच-बीच में पानी की निकासी करें।', 'Synchronize planting with neighbouring fields where feasible.': 'जहाँ संभव हो, आसपास के खेतों के साथ रोपाई का समय एक जैसा रखें।', 'Use locally recommended rice varieties with resistance or tolerance to WBPH.': 'WBPH के प्रति प्रतिरोधी या सहनशील स्थानीय रूप से अनुशंसित धान की किस्में उगाएँ।', 'Monitor hopper populations using suitable light traps and field inspections.': 'उपयुक्त प्रकाश प्रपंचों और खेत निरीक्षण के माध्यम से हॉपर की संख्या पर नज़र रखें।', 'Remove post-harvest rice stubble and avoid ratooning where recommended by local agricultural guidance.': 'स्थानीय कृषि सलाह के अनुसार कटाई के बाद धान के ठूँठ हटाएँ और जहाँ सलाह दी गई हो वहाँ रैटून फसल लेने से बचें।', 'Conserve Cyrtorhinus lividipennis, an important natural predator of planthopper eggs and young stages.': 'Cyrtorhinus lividipennis का संरक्षण करें। यह प्लांट हॉपर के अंडों और शुरुआती अवस्थाओं का महत्वपूर्ण प्राकृतिक शिकारी है।', 'Conserve spiders, ladybird beetles, ground beetles and other beneficial predators.': 'मकड़ियों, लेडीबर्ड बीटल, ग्राउंड बीटल और अन्य लाभकारी शिकारी जीवों का संरक्षण करें।', 'Anagrus species are reported as egg parasitoids of planthoppers.': 'Anagrus प्रजातियों को प्लांट हॉपर के अंडों का परजीवी बताया गया है।', 'Pachygonatopus species are reported as biological control agents of planthoppers.': 'Pachygonatopus प्रजातियों को प्लांट हॉपर के जैविक नियंत्रण कारक के रूप में बताया गया है।', 'Avoid unnecessary broad-spectrum insecticide applications that can destroy natural enemies.': 'ऐसे व्यापक प्रभाव वाले कीटनाशकों का अनावश्यक उपयोग न करें जो प्राकृतिक शत्रुओं को नष्ट कर सकते हैं।', 'Monitor the balance between pest populations and natural enemy populations.': 'कीटों की संख्या और उनके प्राकृतिक शत्रुओं की संख्या के बीच संतुलन पर नज़र रखें।', 'Neem-based botanical preparations may be considered under locally validated rice IPM guidance.': 'स्थानीय रूप से सत्यापित धान IPM मार्गदर्शन के अंतर्गत नीम आधारित वनस्पति तैयारियों पर विचार किया जा सकता है।', 'Neem seed kernel extract (NSKE) is included in TNAU botanical management guidance for WBPH.': 'WBPH के लिए TNAU के वनस्पति-आधारित प्रबंधन मार्गदर्शन में नीम बीज गिरी अर्क (NSKE) शामिल है।', 'Andrographis paniculata botanical preparations are mentioned in TNAU guidance.': 'TNAU के मार्गदर्शन में Andrographis paniculata से बनी वनस्पति तैयारियों का उल्लेख है।', 'Garlic, ginger and chilli-based botanical extracts are also mentioned in TNAU guidance.': 'TNAU के मार्गदर्शन में लहसुन, अदरक और मिर्च आधारित वनस्पति अर्क का भी उल्लेख है।', 'Use only correctly prepared and locally recommended botanical formulations.': 'केवल सही तरीके से तैयार और स्थानीय रूप से अनुशंसित वनस्पति फॉर्मूलेशन का उपयोग करें।', 'Monitor pest populations after botanical management and consult local agricultural experts if infestation continues.': 'वनस्पति-आधारित प्रबंधन के बाद कीटों की संख्या पर नज़र रखें। यदि प्रकोप जारी रहे, तो स्थानीय कृषि विशेषज्ञों से सलाह लें।', 'Consider chemical intervention only after confirming the pest and assessing field infestation.': 'कीट की पहचान की पुष्टि करने और खेत में प्रकोप का आकलन करने के बाद ही रासायनिक उपायों पर विचार करें।', 'Use the locally applicable economic threshold and consider the abundance of natural predators.': 'स्थानीय रूप से लागू आर्थिक क्षति सीमा का उपयोग करें और प्राकृतिक शिकारी जीवों की संख्या को भी ध्यान में रखें।', 'Select only insecticides currently registered for the specific pest and rice crop in India.': 'भारत में इस विशेष कीट और धान की फसल के लिए वर्तमान में पंजीकृत कीटनाशकों का ही चयन करें।', 'Verify the current CIBRC registration and approved product label before selecting a pesticide.': 'कीटनाशक चुनने से पहले वर्तमान CIBRC पंजीकरण और स्वीकृत उत्पाद लेबल की जाँच करें।', 'Follow the approved label for application method, dose, protective equipment and waiting period.': 'प्रयोग की विधि, मात्रा, सुरक्षा उपकरण और प्रतीक्षा अवधि के लिए स्वीकृत लेबल का पालन करें।', 'Avoid unnecessary broad-spectrum insecticides because they may destroy natural enemies and contribute to pest resurgence.': 'अनावश्यक व्यापक प्रभाव वाले कीटनाशकों से बचें, क्योंकि वे प्राकृतिक शत्रुओं को नष्ट कर सकते हैं और कीटों के दोबारा बढ़ने का कारण बन सकते हैं।', 'Do not apply pesticides solely on the basis of the AI prediction.': 'केवल AI के अनुमान के आधार पर कीटनाशकों का प्रयोग न करें।', 'Use these thresholds as monitoring and decision-support references. They are not automatic instructions to apply pesticides.': 'इन सीमाओं का उपयोग निगरानी और निर्णय लेने में सहायता के लिए करें। ये कीटनाशक छिड़कने के स्वतः निर्देश नहीं हैं।', 'Monitoring Reference: TNAU WBPH economic threshold guidance — Condition: When predatory spiders are absent — Threshold: 1 hopper per tiller — Note: TNAU lists this as an economic threshold reference. Confirm its applicability to the local crop stage and field conditions before taking management decisions.': 'निगरानी संदर्भ: TNAU का WBPH आर्थिक सीमा मार्गदर्शन — स्थिति: जब शिकारी मकड़ियाँ मौजूद न हों — सीमा: प्रति धान तना 1 हॉपर — टिप्पणी: TNAU इसे आर्थिक सीमा के संदर्भ के रूप में बताता है। प्रबंधन का निर्णय लेने से पहले स्थानीय फसल अवस्था और खेत की परिस्थितियों के अनुसार इसकी उपयुक्तता की पुष्टि करें।', 'Monitoring Reference: TNAU WBPH economic threshold guidance — Condition: When one predatory spider per hill is present — Threshold: 2 hoppers per tiller — Note: TNAU lists this threshold under the stated predator condition. Use local agricultural extension advice before deciding on intervention.': 'निगरानी संदर्भ: TNAU का WBPH आर्थिक सीमा मार्गदर्शन — स्थिति: जब प्रत्येक धान के गुच्छे में एक शिकारी मकड़ी मौजूद हो — सीमा: प्रति धान तना 2 हॉपर — टिप्पणी: TNAU इस शिकारी की स्थिति में यह सीमा बताता है। कोई उपाय करने से पहले स्थानीय कृषि विस्तार अधिकारी की सलाह लें।', 'Monitoring Indicator: Early infestation — Signs: Presence of hoppers near the plant base without extensive visible crop damage.': 'निगरानी संकेतक: शुरुआती प्रकोप — लक्षण: पौधे के आधार के पास हॉपर की मौजूदगी, लेकिन फसल को व्यापक दृश्य नुकसान नहीं।', 'Monitoring Indicator: Severe infestation — Signs: Increasing hopper numbers, yellowing, stunted growth and visible patches of hopper burn.': 'निगरानी संकेतक: गंभीर प्रकोप — लक्षण: हॉपर की बढ़ती संख्या, पत्तियों का पीला पड़ना, रुकी हुई वृद्धि और हॉपर बर्न के स्पष्ट धब्बे।', 'No specific product has been verified for this pest and crop in the current database. Consult local agricultural extension guidance before selecting a product.': 'वर्तमान डेटाबेस में इस कीट और फसल के लिए किसी विशिष्ट उत्पाद की पुष्टि नहीं की गई है। उत्पाद चुनने से पहले स्थानीय कृषि विस्तार मार्गदर्शन लें।', 'Cost information is not yet available. Prices will be added after local product and application costs are verified.': 'लागत की जानकारी अभी उपलब्ध नहीं है। स्थानीय उत्पाद और उपयोग की लागत की पुष्टि होने के बाद कीमतें जोड़ी जाएँगी।', 'Maintain suitable spacing between rice plants.': 'धान के पौधों के बीच उचित दूरी बनाए रखें।', 'Monitor the base of rice plants regularly.': 'धान के पौधों के आधार की नियमित रूप से जाँच करें।', 'Conserve spiders, parasitoids and other natural enemies.': 'मकड़ियों, परजीवियों और अन्य प्राकृतिक शत्रुओं का संरक्षण करें।', 'Follow synchronized planting and suitable crop management practices.': 'एक ही समय पर रोपाई और उपयुक्त फसल प्रबंधन पद्धतियों का पालन करें।', 'Maintain field sanitation after harvesting.': 'कटाई के बाद खेत की स्वच्छता बनाए रखें।', 'Avoid unnecessary pesticide applications that may cause pest resurgence.': 'ऐसे अनावश्यक कीटनाशक प्रयोग से बचें जिनसे कीटों का दोबारा प्रकोप बढ़ सकता है।', 'Inspect rice tillers regularly and record hopper numbers. Monitor the presence of natural enemies and signs of hopper burn. Compare field observations with locally applicable thresholds. Reassess the infestation after management and consult agricultural extension personnel before further intervention.': 'धान के पौधों के तनों का नियमित निरीक्षण करें और हॉपर की संख्या दर्ज करें। प्राकृतिक शत्रुओं की मौजूदगी और हॉपर बर्न के लक्षणों पर नज़र रखें। खेत में किए गए निरीक्षण की तुलना स्थानीय रूप से लागू सीमाओं से करें। प्रबंधन के बाद प्रकोप का दोबारा आकलन करें और आगे कोई उपाय करने से पहले कृषि विस्तार अधिकारियों से सलाह लें।', 'Follow the actions and inspection stages recorded in the verified pest recommendation database.': 'सत्यापित कीट सिफारिश डेटाबेस में दर्ज कार्यों और निरीक्षण चरणों का पालन करें।', 'Short-term action': 'अल्पकालिक कार्रवाई', 'Follow-up management': 'अनुवर्ती प्रबंधन', 'Long-term action': 'दीर्घकालिक कार्रवाई', 'As specified in the inspection guidance': 'निरीक्षण मार्गदर्शन में बताए अनुसार', 'Inspect the lower portions of rice plants and tillers for nymphs and adult WBPH.': 'धान के पौधों और तनों के निचले हिस्सों में निम्फ और वयस्क WBPH की जाँच करें।', 'Look for yellowing leaves, stunted growth and early hopper burn symptoms.': 'पत्तियों का पीला पड़ना, रुकी हुई वृद्धि और हॉपर बर्न के शुरुआती लक्षण देखें।', 'Count the number of hoppers on representative rice tillers.': 'चुने हुए प्रतिनिधि धान के तनों पर हॉपर की संख्या गिनें।', 'Observe the presence of spiders and other beneficial insects.': 'मकड़ियों और अन्य लाभकारी कीटों की मौजूदगी देखें।', 'Record affected field locations and the crop growth stage.': 'प्रभावित खेत के स्थानों और फसल की वृद्धि अवस्था को दर्ज करें।', 'Confirm pest identification before considering any treatment.': 'किसी भी उपचार पर विचार करने से पहले कीट की पहचान की पुष्टि करें।', 'Repeat field inspections and record changes in hopper populations.': 'खेत का दोबारा निरीक्षण करें और हॉपर की संख्या में होने वाले बदलाव दर्ज करें।', 'Compare observed hopper numbers with locally applicable monitoring thresholds.': 'देखे गए हॉपर की संख्या की तुलना स्थानीय रूप से लागू निगरानी सीमाओं से करें।', 'Maintain suitable water management and field spacing.': 'पानी का उचित प्रबंधन करें और खेत में पौधों के बीच सही दूरी बनाए रखें।', 'Conserve natural predators and parasitoids.': 'प्राकृतिक शिकारी जीवों और परजीवियों का संरक्षण करें।', 'Consider locally validated botanical or biological management options.': 'स्थानीय रूप से सत्यापित वनस्पति-आधारित या जैविक प्रबंधन विकल्पों पर विचार करें।', 'Consult agricultural extension personnel if pest populations continue to increase.': 'यदि कीटों की संख्या लगातार बढ़ती रहे, तो कृषि विस्तार अधिकारियों से सलाह लें।', 'Follow balanced and split fertilizer application.': 'उर्वरकों का संतुलित उपयोग करें और उन्हें विभाजित खुराकों में दें।', 'Coordinate planting schedules with neighbouring farmers where feasible.': 'जहाँ संभव हो, पड़ोसी किसानों के साथ रोपाई का समय समन्वित करें।', 'Maintain suitable post-harvest field sanitation.': 'कटाई के बाद खेत की उचित स्वच्छता बनाए रखें।', 'Monitor rice fields regularly throughout the growing season.': 'पूरे फसल मौसम में धान के खेतों की नियमित निगरानी करें।', 'Adopt integrated pest management practices to reduce future infestation and protect beneficial insects.': 'भविष्य में कीट प्रकोप कम करने और लाभकारी कीटों की रक्षा के लिए समेकित कीट प्रबंधन पद्धतियाँ अपनाएँ।', 'Inspect the base of rice tillers for nymphs and adults. Record hopper numbers and observe natural enemies.': 'धान के तनों के आधार पर निम्फ और वयस्क कीटों की जाँच करें। हॉपर की संख्या दर्ज करें और प्राकृतिक शत्रुओं पर नज़र रखें।', 'Recount hoppers at representative field locations. Check for yellowing, stunted growth and hopper burn.': 'खेत के चुने हुए स्थानों पर हॉपर की संख्या फिर से गिनें। पत्तियों का पीला पड़ना, रुकी हुई वृद्धि और हॉपर बर्न की जाँच करें।', 'Inspect the field again to assess hopper population changes, crop recovery and natural enemy activity.': 'हॉपर की संख्या में बदलाव, फसल की सुधार स्थिति और प्राकृतिक शत्रुओं की गतिविधि का आकलन करने के लिए खेत का फिर से निरीक्षण करें।', 'Brand information below is mapped to the detected rice pest. Manufacturer product information and online seller prices are reference data, not a substitute for the current container label or local agricultural advice.': 'नीचे दी गई ब्रांड जानकारी पहचाने गए धान के कीट से संबंधित है। निर्माता की उत्पाद जानकारी और ऑनलाइन विक्रेता की कीमतें केवल संदर्भ के लिए हैं; ये वर्तमान पैक लेबल या स्थानीय कृषि सलाह का विकल्प नहीं हैं।', 'No brand-specific products are mapped to this rice pest yet.': 'इस धान के कीट के लिए अभी किसी ब्रांड-विशिष्ट उत्पाद को सूचीबद्ध नहीं किया गया है।', 'No species-specific chemical treatment recommendation has been verified for this record.': 'इस रिकॉर्ड के लिए इस प्रजाति पर विशेष रासायनिक उपचार की कोई सत्यापित सिफारिश उपलब्ध नहीं है।', 'Do not use Brown Plant Hopper pesticide thresholds or treatment schedules as a substitute for Small Brown Plant Hopper guidance.': 'Small Brown Plant Hopper के मार्गदर्शन के स्थान पर Brown Plant Hopper कीटनाशक सीमाओं या उपचार समय-सारणी का उपयोग न करें।', 'Before any chemical intervention, confirm the insect species and consult the local agricultural extension office.': 'कोई भी रासायनिक उपाय करने से पहले कीट की प्रजाति की पुष्टि करें और स्थानीय कृषि विस्तार कार्यालय से सलाह लें।', 'Use only products currently registered for the specific pest and crop, following the approved product label.': 'केवल उस विशिष्ट कीट और फसल के लिए वर्तमान में पंजीकृत उत्पादों का उपयोग करें और स्वीकृत उत्पाद लेबल का पालन करें।', 'Inspect rice plants and look for small brown planthoppers.': 'धान के पौधों का निरीक्षण करें और छोटे भूरे प्लांट हॉपर की तलाश करें।', 'Collect clear photographs or specimens for expert identification.': 'विशेषज्ञ द्वारा पहचान के लिए स्पष्ट तस्वीरें या नमूने एकत्र करें।', 'Record the affected field area and number of insects observed.': 'प्रभावित खेत का क्षेत्र और देखे गए कीटों की संख्या दर्ज करें।', 'Check for yellowing, stunting and possible virus-associated symptoms.': 'पत्तियों का पीला पड़ना, वृद्धि रुकना और वायरस से जुड़े संभावित लक्षण देखें।', 'Do not apply pesticides based only on the model prediction.': 'केवल मॉडल के अनुमान के आधार पर कीटनाशकों का प्रयोग न करें।', 'Repeat field inspections and record whether insect numbers are increasing.': 'खेत का बार-बार निरीक्षण करें और दर्ज करें कि कीटों की संख्या बढ़ रही है या नहीं।', 'Check affected plants for signs of possible virus infection.': 'प्रभावित पौधों में संभावित वायरस संक्रमण के लक्षणों की जाँच करें।', 'Confirm identification with a local agricultural extension officer or entomologist.': 'स्थानीय कृषि विस्तार अधिकारी या कीट-विज्ञानी से पहचान की पुष्टि कराएँ।', 'Avoid unnecessary insecticide applications until the pest is confirmed.': 'कीट की पुष्टि होने तक अनावश्यक कीटनाशक प्रयोग से बचें।', 'Follow locally validated rice pest management advice.': 'स्थानीय रूप से सत्यापित धान कीट प्रबंधन सलाह का पालन करें।', 'Maintain regular pest surveillance throughout the growing season.': 'पूरे फसल मौसम में कीटों की नियमित निगरानी करें।', 'Keep records of pest occurrence and affected field locations.': 'कीट की उपस्थिति और प्रभावित खेत के स्थानों का रिकॉर्ड रखें।', 'Use locally recommended healthy planting material and crop management practices.': 'स्थानीय रूप से अनुशंसित स्वस्थ रोपण सामग्री और फसल प्रबंधन पद्धतियों का उपयोग करें।', 'Consult agricultural experts about locally suitable resistant or tolerant varieties.': 'स्थानीय परिस्थितियों के लिए उपयुक्त प्रतिरोधी या सहनशील किस्मों के बारे में कृषि विशेषज्ञों से सलाह लें।', 'Update the management plan when India-specific research or extension guidance becomes available.': 'भारत-विशिष्ट अनुसंधान या कृषि विस्तार मार्गदर्शन उपलब्ध होने पर प्रबंधन योजना को अद्यतन करें।', 'No verified species-specific economic threshold is currently available for this pest in our database. Continue monitoring the field and consult local agricultural experts for crop-specific guidance.': 'हमारे डेटाबेस में इस कीट के लिए प्रजाति-विशिष्ट आर्थिक क्षति सीमा की सत्यापित जानकारी उपलब्ध नहीं है। खेत की निगरानी जारी रखें और फसल-विशिष्ट मार्गदर्शन के लिए स्थानीय कृषि विशेषज्ञों से सलाह लें।', 'Continue field monitoring and record insect numbers and crop symptoms. Obtain expert confirmation of species identity. Use locally validated management recommendations before considering any treatment.': 'खेत की निगरानी जारी रखें और कीटों की संख्या तथा फसल के लक्षण दर्ज करें। कीट की प्रजाति की पहचान की पुष्टि विशेषज्ञ से कराएँ। किसी भी उपचार पर विचार करने से पहले स्थानीय रूप से सत्यापित प्रबंधन सिफारिशों का उपयोग करें।', 'No species-specific organic management recommendation has been verified for this record.': 'इस रिकॉर्ड के लिए प्रजाति-विशिष्ट जैविक प्रबंधन की कोई सत्यापित सिफारिश उपलब्ध नहीं है।', 'No species-specific monitoring schedule has been verified for this record.': 'इस रिकॉर्ड के लिए प्रजाति-विशिष्ट निगरानी समय-सारणी की कोई सत्यापित जानकारी उपलब्ध नहीं है।', 'Top prediction score:': 'सबसे अधिक अनुमान स्कोर:', 'Selected Crop:': 'चुनी गई फसल:', 'Verified Recommendation Available': 'सत्यापित सिफारिश उपलब्ध है', 'Low Model Score': 'मॉडल स्कोर कम है', 'Intermediate Model Score - Verify Prediction': 'मध्यम मॉडल स्कोर – अनुमान की पुष्टि करें', 'Immediate Action': 'तत्काल कार्रवाई', 'Short Term Action': 'अल्पकालिक कार्रवाई', 'Long Term Action': 'दीर्घकालिक कार्रवाई', 'Early infestation': 'शुरुआती प्रकोप', 'Severe infestation': 'गंभीर प्रकोप', 'Price not found': 'कीमत उपलब्ध नहीं', 'Not confirmed for this brand. Quantity calculation is disabled.': 'इस ब्रांड के लिए मात्रा की पुष्टि नहीं हुई है। मात्रा की गणना बंद है।', 'Not Added Current Brand Label Dose Not Confirmed': 'जोड़ा नहीं गया – वर्तमान ब्रांड लेबल पर मात्रा की पुष्टि नहीं हुई है', 'Manufacturer Page Reference Verify Current Pack Label': 'निर्माता पृष्ठ संदर्भ – वर्तमान पैक लेबल की पुष्टि करें', 'Use only if the current product container label confirms the crop-pest use, dose and safety directions. Online prices vary by seller and location.': 'इसका उपयोग तभी करें जब वर्तमान उत्पाद पैक लेबल में फसल और कीट के लिए उपयोग, मात्रा तथा सुरक्षा निर्देशों की पुष्टि हो। ऑनलाइन कीमतें विक्रेता और स्थान के अनुसार बदलती हैं।', 'Pack sizes and prices are not yet available for this brand.': 'इस ब्रांड के पैक आकार और कीमतें अभी उपलब्ध नहीं हैं।', "Do not substitute Fax prices for Fisto. Confirm Fisto's own pack sizes and local price.": 'Fisto के लिए Fax की कीमतों का उपयोग न करें। Fisto के अपने पैक आकार और स्थानीय कीमत की पुष्टि करें।', 'Do not use price or pack data for other Imidacloprid brands. Verify exact Imicon Super label.': 'अन्य Imidacloprid ब्रांडों की कीमत या पैक जानकारी का उपयोग न करें। Imicon Super के सटीक लेबल की पुष्टि करें।', 'Do not treat this as Benzpyrimoxan 10% SC. Confirm current product pack label and price.': 'इसे Benzpyrimoxan 10% SC न मानें। वर्तमान उत्पाद पैक लेबल और कीमत की पुष्टि करें।', "Enter your field area and select a product. The calculator displays the manufacturer's published dose range where available. Pack cost is estimated only when matching pack prices are present in the database.": 'अपने खेत का क्षेत्रफल दर्ज करें और उत्पाद चुनें। जहाँ उपलब्ध हो, कैलकुलेटर निर्माता द्वारा प्रकाशित मात्रा की सीमा दिखाता है। पैक की लागत का अनुमान तभी लगाया जाता है जब डेटाबेस में उसी उत्पाद के पैक की कीमत उपलब्ध हो।', 'Online seller prices are indicative snapshots, not MRP or guaranteed local prices. Confirm the current product label, registration, price and local suitability before purchase or application. Do not apply a pesticide based only on an AI prediction.': 'ऑनलाइन विक्रेता की कीमतें केवल उस समय की संकेतात्मक कीमतें हैं; ये MRP या स्थानीय कीमत की गारंटी नहीं हैं। खरीदने या उपयोग करने से पहले वर्तमान उत्पाद लेबल, पंजीकरण, कीमत और स्थानीय उपयुक्तता की पुष्टि करें। केवल AI के अनुमान के आधार पर कीटनाशक का प्रयोग न करें।', 'Maximum published rate (conservative pack estimate)': 'प्रकाशित अधिकतम मात्रा (सावधानीपूर्ण पैक अनुमान)', 'Minimum published rate': 'प्रकाशित न्यूनतम मात्रा'})


# Additional Hindi translations from the latest Small Brown Plant Hopper result.
PHRASES.setdefault('hi', {}).update({'The model score is below the configured reliability threshold. Reference information is displayed below for review, but the pest identification should be confirmed before taking action.': 'मॉडल का स्कोर निर्धारित विश्वसनीयता सीमा से कम है। समीक्षा के लिए नीचे संदर्भ जानकारी दी गई है, लेकिन कोई कार्रवाई करने से पहले कीट की पहचान की पुष्टि करें।', 'Reference Information – Verify Before Use': 'संदर्भ जानकारी – उपयोग से पहले पुष्टि करें', 'The details below are shown because reference information exists in the database. They are not necessarily verified for the selected crop or this particular image. Confirm the pest and consult a local agricultural expert before applying any treatment.': 'नीचे दिए गए विवरण डेटाबेस में संदर्भ जानकारी उपलब्ध होने के कारण दिखाए गए हैं। जरूरी नहीं कि ये चुनी गई फसल या इस विशेष छवि के लिए सत्यापित हों। कोई भी उपचार करने से पहले कीट की पुष्टि करें और स्थानीय कृषि विशेषज्ञ से सलाह लें।', 'The model score is low. Treat the identification as uncertain and do not select a pesticide based only on this result.': 'मॉडल का स्कोर कम है। इस पहचान को अनिश्चित मानें और केवल इस परिणाम के आधार पर कीटनाशक न चुनें।', 'Small brown planthoppers may be found feeding on rice plants.': 'छोटे भूरे प्लांट हॉपर धान के पौधों पर भोजन करते हुए पाए जा सकते हैं।', 'Nymphs and adults use piercing-sucking mouthparts to feed on plant sap.': 'निम्फ और वयस्क कीट पौधों का रस चूसने के लिए छेदने और चूसने वाले मुखांगों का उपयोग करते हैं।', 'Heavy populations can weaken rice plants and cause economic damage.': 'कीटों की अधिक संख्या धान के पौधों को कमजोर कर सकती है और आर्थिक नुकसान पहुँचा सकती है।', 'The insect is capable of transmitting rice stripe virus and rice streaked dwarf virus.': 'यह कीट राइस स्ट्राइप वायरस और राइस स्ट्रीक्ड ड्वार्फ वायरस फैला सकता है।', 'Visual identification should be confirmed by examining insect characteristics because similar planthopper species can occur together.': 'कीटों की बाहरी विशेषताओं की जाँच करके दृश्य पहचान की पुष्टि करें, क्योंकि प्लांट हॉपर की मिलती-जुलती प्रजातियाँ एक साथ पाई जा सकती हैं।', 'Small Brown Plant Hopper (Laodelphax striatellus) feeds on plant sap and can damage rice under high population densities. It is also a vector of rice stripe virus and rice streaked dwarf virus. The species has been recorded on rice in India, including an historical record from Punjab. Local occurrence and severity should be confirmed by an agricultural expert.': 'Small Brown Plant Hopper (Laodelphax striatellus) पौधों का रस चूसता है और इसकी संख्या अधिक होने पर धान को नुकसान पहुँचा सकता है। यह राइस स्ट्राइप वायरस और राइस स्ट्रीक्ड ड्वार्फ वायरस का वाहक भी है। भारत में धान पर इस प्रजाति का रिकॉर्ड दर्ज किया गया है, जिसमें पंजाब का एक ऐतिहासिक रिकॉर्ड भी शामिल है। स्थानीय उपस्थिति और प्रकोप की गंभीरता की पुष्टि कृषि विशेषज्ञ से करें।', 'Inspect rice plants regularly for planthoppers, especially around the lower portions of plants.': 'धान के पौधों का नियमित निरीक्षण करें, विशेषकर पौधों के निचले हिस्सों में प्लांट हॉपर की जाँच करें।', 'Record the number of insects observed and the location of affected plants.': 'देखे गए कीटों की संख्या और प्रभावित पौधों के स्थान को दर्ज करें।', 'Monitor for unusual yellowing, stunting and other symptoms that may indicate virus infection.': 'पत्तियों का असामान्य पीलापन, पौधों की रुकी हुई वृद्धि और वायरस संक्रमण के अन्य संभावित लक्षणों पर नज़र रखें।', 'Maintain field records of pest observations and crop growth stages.': 'कीटों के निरीक्षण और फसल की वृद्धि अवस्थाओं का खेत रिकॉर्ड बनाए रखें।', 'Seek confirmation from a qualified agricultural expert when small brown plant hopper is suspected.': 'Small Brown Plant Hopper होने का संदेह हो तो योग्य कृषि विशेषज्ञ से इसकी पहचान की पुष्टि कराएँ।', 'Stage: प्रारंभिक निरीक्षण': 'चरण: प्रारंभिक निरीक्षण', 'Action: Inspect rice plants for planthoppers and collect specimens or photographs for identification.': 'कार्य: धान के पौधों में प्लांट हॉपर की जाँच करें और पहचान के लिए नमूने या तस्वीरें एकत्र करें।', 'Stage: अनुवर्ती निरीक्षण': 'चरण: अनुवर्ती निरीक्षण', 'Action: Reinspect representative field locations and record changes in insect numbers and crop symptoms.': 'कार्य: खेत के चुने हुए स्थानों का दोबारा निरीक्षण करें और कीटों की संख्या तथा फसल के लक्षणों में बदलाव दर्ज करें।', 'Stage: Expert verification': 'चरण: विशेषज्ञ द्वारा पुष्टि', 'Action: Obtain confirmation of species identity and locally appropriate management advice.': 'कार्य: कीट की प्रजाति की पहचान की पुष्टि कराएँ और स्थानीय परिस्थितियों के अनुसार प्रबंधन सलाह प्राप्त करें।', 'Monitor rice fields regularly for planthopper activity.': 'प्लांट हॉपर की गतिविधि पर नज़र रखने के लिए धान के खेतों की नियमित निगरानी करें।', 'Record unusual crop symptoms and pest occurrence.': 'फसल के असामान्य लक्षणों और कीटों की उपस्थिति का रिकॉर्ड रखें।', 'Confirm the identity of suspected planthopper species.': 'संदिग्ध प्लांट हॉपर प्रजाति की पहचान की पुष्टि करें।', 'Follow locally recommended rice crop management practices.': 'स्थानीय रूप से अनुशंसित धान फसल प्रबंधन पद्धतियों का पालन करें।', 'Seek agricultural extension advice when pest populations increase.': 'कीटों की संख्या बढ़ने पर कृषि विस्तार अधिकारियों से सलाह लें।', 'Small Brown Plant Hopper': 'छोटा भूरा प्लांट हॉपर', 'Rice': 'धान', 'Low Model Score': 'मॉडल स्कोर कम है', 'Top prediction score:': 'सबसे अधिक अनुमान स्कोर:', 'Selected Crop:': 'चुनी गई फसल:', 'Biological': 'जैविक नियंत्रण', 'Organic': 'जैविक/प्राकृतिक उपाय', 'Cultural': 'कृषि-सांस्कृतिक उपाय', 'Chemical': 'रासायनिक नियंत्रण', 'Stage': 'चरण', 'Action': 'कार्य', 'Early inspection': 'प्रारंभिक निरीक्षण', 'Follow-up inspection': 'अनुवर्ती निरीक्षण', 'Expert verification': 'विशेषज्ञ द्वारा पुष्टि', 'Uploaded pest image': 'अपलोड की गई कीट की छवि', 'Short-term action': 'अल्पकालिक कार्रवाई', 'Long-term action': 'दीर्घकालिक कार्रवाई', 'Follow-up management': 'अनुवर्ती प्रबंधन', 'Immediate Action': 'तत्काल कार्रवाई', 'Short Term Action': 'अल्पकालिक कार्रवाई', 'Long Term Action': 'दीर्घकालिक कार्रवाई', 'Cost information is not yet available. Prices will be added after local product and application costs are verified.': 'लागत की जानकारी अभी उपलब्ध नहीं है। स्थानीय उत्पाद और उपयोग की लागत की पुष्टि होने के बाद कीमतें जोड़ी जाएँगी।', 'No brand-specific products are mapped to this rice pest yet.': 'इस धान के कीट के लिए अभी किसी ब्रांड-विशिष्ट उत्पाद को सूचीबद्ध नहीं किया गया है।', 'Brand information below is mapped to the detected rice pest. Manufacturer product information and online seller prices are reference data, not a substitute for the current container label or local agricultural advice.': 'नीचे दी गई ब्रांड जानकारी पहचाने गए धान के कीट से संबंधित है। निर्माता की उत्पाद जानकारी और ऑनलाइन विक्रेता की कीमतें केवल संदर्भ हैं; ये वर्तमान पैक लेबल या स्थानीय कृषि सलाह का विकल्प नहीं हैं।'})


# Tamil translations added for the pest-result content supplied by the user.
PHRASES.setdefault('ta', {}).update({"This score is the model's softmax output. It is not a calibrated probability or a guarantee that the prediction is correct.": 'இந்த மதிப்பெண் மாதிரியின் Softmax வெளியீடாகும். இது அளவுத்திருத்தம் செய்யப்பட்ட நிகழ்தகவு அல்ல; கணிப்பு சரியானது என்பதற்கான உத்தரவாதமும் அல்ல.', 'The AI model identified the following three highest-scoring pest classes from the uploaded image.': 'பதிவேற்றிய படத்திலிருந்து அதிக மதிப்பெண் பெற்ற மூன்று பூச்சி வகைகளை AI மாதிரி அடையாளம் கண்டுள்ளது.', "These scores represent the model's relative prediction outputs. They are not calibrated probabilities or guarantees of correct identification. Confirm the pest before selecting a treatment.": 'இந்த மதிப்பெண்கள் மாதிரியின் ஒப்பீட்டு கணிப்பு வெளியீடுகளைக் குறிக்கின்றன. இவை அளவுத்திருத்தம் செய்யப்பட்ட நிகழ்தகவுகளோ சரியான அடையாளத்திற்கான உத்தரவாதங்களோ அல்ல. சிகிச்சையைத் தேர்ந்தெடுப்பதற்கு முன் பூச்சியை உறுதிப்படுத்தவும்.', 'The model gives a higher score to this pest prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.': 'இந்தப் பூச்சி கணிப்பிற்கு மாதிரி அதிக மதிப்பெண் வழங்கியுள்ளது. இருப்பினும், இது சரியான அடையாளம் என்பதற்கான உத்தரவாதமல்ல. சிகிச்சையைத் தேர்ந்தெடுப்பதற்கு முன் முடிவை உறுதிப்படுத்தவும்.', 'Top prediction score:': 'அதிகபட்ச கணிப்பு மதிப்பெண்:', 'Verified Recommendation Available': 'சரிபார்க்கப்பட்ட பரிந்துரை கிடைக்கிறது', 'Uploaded pest image': 'பதிவேற்றிய பூச்சிப் படம்', 'Selected Crop:': 'தேர்ந்தெடுக்கப்பட்ட பயிர்:', 'Rice': 'நெல்', 'The central leaf of an affected rice tiller develops into a hollow, tubular structure called a silver shoot or onion shoot.': "பாதிக்கப்பட்ட நெல் தூற்றின் நடு இலை, 'வெள்ளித் தண்டு' அல்லது 'வெங்காயத் தண்டு' எனப்படும் உள்ளே காலியான குழாய் போன்ற அமைப்பாக மாறுகிறது.", 'The gall is usually pale green, whitish or silvery and resembles an onion leaf.': 'இந்த வீக்கம் பொதுவாக வெளிர் பச்சை, வெண்மை அல்லது வெள்ளி நிறத்தில் இருந்து வெங்காய இலையைப் போன்ற தோற்றமளிக்கும்.', 'The maggot feeds near the growing point at the base of the rice shoot.': 'புழு, நெல் தண்டின் அடிப்பகுதியில் உள்ள வளர்ச்சிப் புள்ளிக்கு அருகில் உணவுண்கிறது.', 'Affected tillers may become stunted and fail to produce normal panicles.': 'பாதிக்கப்பட்ட தூர்கள் வளர்ச்சி குன்றி, இயல்பான கதிர்களை உருவாக்காமல் போகலாம்.', 'Infested plants may show excessive tillering and abnormal shoot growth.': 'பாதிக்கப்பட்ட நெற்பயிர்களில் அதிக தூர்கள் தோன்றுதல் மற்றும் இயல்பற்ற தண்டு வளர்ச்சி காணப்படலாம்.', 'The symptoms can occur from the nursery stage through the vegetative growth stages.': 'இந்த அறிகுறிகள் நாற்றங்கால் பருவம் முதல் தாவர வளர்ச்சிப் பருவம் வரை தோன்றலாம்.', 'Rice Gall Midge (Orseolia oryzae) is a gall-forming insect pest. Its maggot feeds near the growing point of rice tillers and causes a hollow tubular gall known as a silver shoot or onion shoot. Affected tillers generally fail to produce normal panicles, reducing the number of productive tillers and potentially affecting yield.': "நெல் கால் மிட்ஜ் (Orseolia oryzae) என்பது தண்டு வீக்கத்தை உருவாக்கும் பூச்சியாகும். இதன் புழு நெல் தூர்களின் வளர்ச்சிப் புள்ளிக்கு அருகில் உணவுண்டு, 'வெள்ளித் தண்டு' அல்லது 'வெங்காயத் தண்டு' எனப்படும் உள்ளே காலியான குழாய் போன்ற வீக்கத்தை ஏற்படுத்துகிறது. பாதிக்கப்பட்ட தூர்கள் பொதுவாக இயல்பான கதிர்களை உருவாக்குவதில்லை. இதனால் விளைச்சல் தரும் தூர்களின் எண்ணிக்கை குறைந்து மகசூல் பாதிக்கப்படலாம்.", 'Cultural': 'பயிர் சாகுபடி முறைகள்', 'Biological': 'உயிரியல் கட்டுப்பாடு', 'Organic': 'இயற்கை / அங்கக முறைகள்', 'Chemical': 'வேதியியல் கட்டுப்பாடு', 'Prefer timely or early planting according to the regional crop calendar.': 'பிராந்தியப் பயிர் கால அட்டவணைக்கு ஏற்ப சரியான நேரத்தில் அல்லது முன்கூட்டியே நடவு செய்யவும்.', 'Avoid unnecessarily delayed transplanting in areas prone to gall midge.': 'கால் மிட்ஜ் பாதிப்பு ஏற்படும் பகுதிகளில் தேவையின்றி தாமதமாக நாற்று நடவு செய்வதைத் தவிர்க்கவும்.', 'Harvest the crop and plough the field promptly after harvest where recommended.': 'பரிந்துரைக்கப்பட்ட இடங்களில் அறுவடைக்குப் பிறகு பயிரை அறுவடை செய்து வயலை விரைவாக உழவும்.', 'Remove alternate grass hosts and wild rice around the field where practical and recommended.': 'சாத்தியமான மற்றும் பரிந்துரைக்கப்பட்ட இடங்களில் வயலைச் சுற்றியுள்ள மாற்று புல் புரவலன் தாவரங்களையும் காட்டு நெல்லையும் அகற்றவும்.', 'Avoid staggered planting across neighbouring fields where coordinated planting is feasible.': 'அருகிலுள்ள வயல்களில் ஒருங்கிணைந்த நடவு சாத்தியமானால் வெவ்வேறு நேரங்களில் நடவு செய்வதைத் தவிர்க்கவும்.', 'Apply balanced fertilizers, including potash, according to soil testing and local recommendations.': 'மண் பரிசோதனை மற்றும் உள்ளூர் பரிந்துரைகளின்படி பொட்டாஷ் உள்ளிட்ட சமச்சீர் உரங்களை இடவும்.', 'Use light traps to monitor adult midge activity; do not treat trap catches alone as proof that chemical intervention is required.': 'முதிர்ந்த மிட்ஜ் பூச்சிகளின் செயல்பாட்டைக் கண்காணிக்க ஒளிப் பொறிகளைப் பயன்படுத்தவும். பொறியில் பூச்சிகள் சிக்கியுள்ளன என்பதையே வேதியியல் சிகிச்சை தேவை என்பதற்கான ஆதாரமாகக் கருத வேண்டாம்.', 'Conserve Platygaster oryzae, an important parasitoid associated with rice gall midge.': 'நெல் கால் மிட்ஜுடன் தொடர்புடைய முக்கிய ஒட்டுண்ணியான Platygaster oryzae-ஐப் பாதுகாக்கவும்.', 'Where locally recommended, use parasitized galls containing Platygaster oryzae for biological management.': 'உள்ளூரில் பரிந்துரைக்கப்படும் இடங்களில், Platygaster oryzae கொண்ட ஒட்டுண்ணி தாக்கிய வீக்கங்களை உயிரியல் கட்டுப்பாட்டிற்குப் பயன்படுத்தவும்.', 'Conserve other naturally occurring parasitoid wasps that attack gall midge stages.': 'கால் மிட்ஜின் பல்வேறு வளர்ச்சி நிலைகளைத் தாக்கும் இயற்கையாகக் காணப்படும் பிற ஒட்டுண்ணி குளவிகளையும் பாதுகாக்கவும்.', 'Protect spider predators such as Tetragnatha and Argiope in the rice ecosystem.': 'நெல் வயல் சூழலில் Tetragnatha மற்றும் Argiope போன்ற சிலந்தி வேட்டையாடிகளைப் பாதுகாக்கவும்.', 'Avoid unnecessary broad-spectrum insecticide applications that may harm beneficial organisms.': 'நன்மை பயக்கும் உயிரினங்களுக்குத் தீங்கு விளைவிக்கக்கூடிய பரந்த-வீச்சு பூச்சிக்கொல்லிகளைத் தேவையின்றிப் பயன்படுத்த வேண்டாம்.', 'Consult local agricultural extension personnel before arranging parasitoid releases.': 'ஒட்டுண்ணிகளை வெளியிட ஏற்பாடு செய்வதற்கு முன் உள்ளூர் வேளாண் விரிவாக்க அலுவலர்களை அணுகவும்.', 'Prioritize resistant varieties, timely planting, field sanitation and natural-enemy conservation as non-chemical IPM measures.': 'வேதியியல் அல்லாத ஒருங்கிணைந்த பூச்சி மேலாண்மை முறைகளாக எதிர்ப்புத் திறன் கொண்ட ரகங்கள், சரியான நேர நடவு, வயல் தூய்மை மற்றும் இயற்கை எதிரிகளைப் பாதுகாப்பதற்கு முன்னுரிமை அளிக்கவும்.', 'Use locally validated organic rice production practices and approved inputs where applicable.': 'உள்ளூரில் சரிபார்க்கப்பட்ட அங்கக நெல் சாகுபடி முறைகளையும் பொருந்தும் இடங்களில் அங்கீகரிக்கப்பட்ட இடுபொருட்களையும் பயன்படுத்தவும்.', 'Do not assume that a general neem or botanical preparation will control larvae protected inside the gall.': 'வீக்கத்தின் உள்ளே பாதுகாப்பாக இருக்கும் புழுக்களை பொதுவான வேப்பம் அல்லது தாவரத் தயாரிப்புகள் கட்டுப்படுத்தும் என்று கருத வேண்டாம்.', 'No species-specific organic spray dose is included because a suitable verified recommendation has not been established in this database.': 'இந்த தரவுத்தளத்தில் பொருத்தமான சரிபார்க்கப்பட்ட பரிந்துரை இல்லாததால், இந்தப் பூச்சிக்கான குறிப்பிட்ட அங்ககத் தெளிப்பு அளவு சேர்க்கப்படவில்லை.', 'Chemical intervention should be considered only after confirming gall midge infestation and assessing the affected crop stage.': 'கால் மிட்ஜ் பாதிப்பை உறுதிப்படுத்தி, பாதிக்கப்பட்ட பயிரின் வளர்ச்சி நிலையைக் கணித்த பிறகே வேதியியல் நடவடிக்கையைப் பரிசீலிக்க வேண்டும்.', 'Use the locally applicable economic threshold and seek advice from an agricultural extension officer.': 'உள்ளூருக்குப் பொருந்தும் பொருளாதார சேதநிலை வரம்பைப் பயன்படுத்தி, வேளாண் விரிவாக்க அலுவலரின் ஆலோசனையைப் பெறவும்.', 'Select only products currently registered in India for the rice crop and the specific pest.': 'நெல் பயிர் மற்றும் குறிப்பிட்ட பூச்சிக்காக இந்தியாவில் தற்போது பதிவு செய்யப்பட்டுள்ள தயாரிப்புகளை மட்டுமே தேர்ந்தெடுக்கவும்.', 'Check current CIBRC registration and the approved product label before considering any pesticide.': 'எந்தப் பூச்சிக்கொல்லியையும் பரிசீலிப்பதற்கு முன் தற்போதைய CIBRC பதிவையும் அங்கீகரிக்கப்பட்ட தயாரிப்பு லேபிளையும் சரிபார்க்கவும்.', 'Follow the approved label for application method, dose, protective equipment and waiting period.': 'பயன்பாட்டு முறை, அளவு, பாதுகாப்பு உபகரணங்கள் மற்றும் காத்திருப்பு காலம் ஆகியவற்றிற்கு அங்கீகரிக்கப்பட்ட லேபிளைப் பின்பற்றவும்.', 'Do not use an old recommendation from an agricultural webpage as proof that a pesticide is currently registered.': 'வேளாண் இணையப் பக்கத்தில் உள்ள பழைய பரிந்துரையை வைத்து ஒரு பூச்சிக்கொல்லி தற்போது பதிவு செய்யப்பட்டுள்ளதாகக் கருத வேண்டாம்.', 'Do not apply pesticides solely because the image classification model predicts rice gall midge.': 'பட வகைப்படுத்தல் மாதிரி நெல் கால் மிட்ஜ் எனக் கணித்துள்ளது என்பதற்காக மட்டும் பூச்சிக்கொல்லிகளைப் பயன்படுத்த வேண்டாம்.', 'Use these thresholds as monitoring and decision-support references. They are not automatic instructions to apply pesticides.': 'இந்த வரம்புகளை கண்காணிப்பு மற்றும் முடிவெடுப்பதற்கான ஆதாரங்களாகப் பயன்படுத்தவும். இவை தானாகவே பூச்சிக்கொல்லி தெளிக்கச் சொல்லும் அறிவுறுத்தல்கள் அல்ல.', 'Monitoring Reference: NIPHM Rice IPM Package — Crop Stage: Early to late tillering — Threshold: 1 gall per square metre or 10% silver shoots — Note: This is a published monitoring threshold in the NIPHM rice IPM package. Confirm the appropriate regional and crop-stage recommendation before intervention.': 'கண்காணிப்பு ஆதாரம்: NIPHM நெல் ஒருங்கிணைந்த பூச்சி மேலாண்மை தொகுப்பு — பயிர் நிலை: தொடக்கத் தூர்கள் முதல் இறுதித் தூர்கள் வரை — வரம்பு: ஒரு சதுர மீட்டருக்கு 1 வீக்கம் அல்லது 10% வெள்ளித் தண்டுகள் — குறிப்பு: இது NIPHM நெல் IPM தொகுப்பில் வெளியிடப்பட்ட கண்காணிப்பு வரம்பாகும். நடவடிக்கை எடுப்பதற்கு முன் பிராந்தியம் மற்றும் பயிர் நிலைக்கு ஏற்ற பரிந்துரையை உறுதிப்படுத்தவும்.', 'Monitoring Reference: TNAU Rice Crop Protection Guidance — Crop Stage: General field monitoring — Threshold: 10% silver shoots — Note: TNAU lists 10% silver shoots as an economic threshold. Thresholds may differ by region, crop stage and local guidance.': 'கண்காணிப்பு ஆதாரம்: TNAU நெல் பயிர் பாதுகாப்பு வழிகாட்டுதல் — பயிர் நிலை: பொதுவான வயல் கண்காணிப்பு — வரம்பு: 10% வெள்ளித் தண்டுகள் — குறிப்பு: 10% வெள்ளித் தண்டுகளை பொருளாதார சேதநிலையாக TNAU குறிப்பிடுகிறது. பிராந்தியம், பயிர் நிலை மற்றும் உள்ளூர் வழிகாட்டுதலின்படி வரம்புகள் மாறுபடலாம்.', 'Monitoring Indicator: Early infestation — Signs: A small number of silver shoots or tubular galls in the field. Record the affected hills and continue monitoring.': 'கண்காணிப்பு குறியீடு: ஆரம்பகட்டப் பாதிப்பு — அறிகுறிகள்: வயலில் குறைந்த எண்ணிக்கையில் வெள்ளித் தண்டுகள் அல்லது குழாய் வடிவ வீக்கங்கள் காணப்படுதல். பாதிக்கப்பட்ட நெல் குத்துகளின் எண்ணிக்கையைப் பதிவு செய்து கண்காணிப்பைத் தொடரவும்.', 'Monitoring Indicator: Increasing infestation — Signs: Increasing numbers of silver shoots, affected tillers and patches of plants failing to produce normal panicles.': 'கண்காணிப்பு குறியீடு: அதிகரிக்கும் பாதிப்பு — அறிகுறிகள்: வெள்ளித் தண்டுகளின் எண்ணிக்கை அதிகரித்தல், தூர்கள் பாதிக்கப்படுதல் மற்றும் இயல்பான கதிர்களை உருவாக்காத தாவரங்கள் திட்டுத்திட்டாகக் காணப்படுதல்.', 'No specific product has been verified for this pest and crop in the current database. Consult local agricultural extension guidance before selecting a product.': 'தற்போதைய தரவுத்தளத்தில் இந்தப் பூச்சி மற்றும் பயிருக்கு குறிப்பிட்ட தயாரிப்பு எதுவும் சரிபார்க்கப்படவில்லை. தயாரிப்பைத் தேர்ந்தெடுப்பதற்கு முன் உள்ளூர் வேளாண் விரிவாக்க வழிகாட்டுதலைப் பெறவும்.', 'Cost information is not yet available. Prices will be added after local product and application costs are verified.': 'செலவு விவரங்கள் இன்னும் கிடைக்கவில்லை. உள்ளூர் தயாரிப்பு மற்றும் பயன்பாட்டுச் செலவுகள் சரிபார்க்கப்பட்ட பிறகு விலைகள் சேர்க்கப்படும்.', 'Grow locally recommended resistant or tolerant rice varieties.': 'உள்ளூரில் பரிந்துரைக்கப்படும் எதிர்ப்புத் திறன் அல்லது தாங்கும் திறன் கொண்ட நெல் ரகங்களைப் பயிரிடவும்.', 'Follow timely planting and transplanting schedules.': 'சரியான நேரத்தில் விதைத்தல் மற்றும் நாற்று நடவு அட்டவணைகளைப் பின்பற்றவும்.', 'Avoid staggered planting where coordinated planting is feasible.': 'ஒருங்கிணைந்த நடவு சாத்தியமான இடங்களில் வெவ்வேறு நேரங்களில் நடவு செய்வதைத் தவிர்க்கவும்.', 'Remove alternate grass hosts and wild rice where practical.': 'சாத்தியமான இடங்களில் மாற்றுப் புல் புரவலன் தாவரங்களையும் காட்டு நெல்லையும் அகற்றவும்.', 'Maintain field sanitation after harvest.': 'அறுவடைக்குப் பிறகு வயலைத் தூய்மையாக வைத்திருக்கவும்.', 'Apply balanced fertilizers according to soil testing and local recommendations.': 'மண் பரிசோதனை மற்றும் உள்ளூர் பரிந்துரைகளின்படி சமச்சீர் உரங்களை இடவும்.', 'Conserve natural parasitoids and predators.': 'இயற்கையான ஒட்டுண்ணிகள் மற்றும் வேட்டையாடி உயிரினங்களைப் பாதுகாக்கவும்.', 'Monitor rice fields regularly, especially during vulnerable vegetative stages.': 'குறிப்பாக பாதிப்புக்குள்ளாகக்கூடிய தாவர வளர்ச்சி நிலைகளில் நெல் வயல்களைத் தொடர்ந்து கண்காணிக்கவும்.', 'Continue inspecting rice hills for silver shoots and tubular galls. Record the percentage of affected tillers and compare it with the locally applicable economic threshold. Monitor crop growth and natural enemies. Consult agricultural extension personnel before deciding on chemical intervention.': 'நெல் குத்துகளில் வெள்ளித் தண்டுகள் மற்றும் குழாய் வடிவ வீக்கங்கள் உள்ளனவா எனத் தொடர்ந்து ஆய்வு செய்யவும். பாதிக்கப்பட்ட தூர்களின் சதவீதத்தைப் பதிவு செய்து உள்ளூருக்குப் பொருந்தும் பொருளாதார சேதநிலை வரம்புடன் ஒப்பிடவும். பயிர் வளர்ச்சியையும் இயற்கை எதிரிகளையும் கண்காணிக்கவும். வேதியியல் நடவடிக்கையை முடிவு செய்வதற்கு முன் வேளாண் விரிவாக்க அலுவலர்களை அணுகவும்.', 'Follow the actions and inspection stages recorded in the verified pest recommendation database.': 'சரிபார்க்கப்பட்ட பூச்சி பரிந்துரை தரவுத்தளத்தில் பதிவுசெய்யப்பட்ட செயல்கள் மற்றும் ஆய்வு நிலைகளைப் பின்பற்றவும்.', 'Short-term action': 'குறுகியகால நடவடிக்கை', 'Follow-up management': 'தொடர்நிலை மேலாண்மை', 'Long-term action': 'நீண்டகால நடவடிக்கை', 'As specified in the inspection guidance': 'ஆய்வு வழிகாட்டுதலில் குறிப்பிடப்பட்டபடி', 'Inspect the rice nursery and field for abnormal central leaves.': 'நெல் நாற்றங்காலிலும் வயலிலும் இயல்பற்ற நடு இலைகள் உள்ளனவா என ஆய்வு செய்யவும்.', 'Look for hollow tubular silver shoots or onion-like galls.': 'உள்ளே காலியான குழாய் போன்ற வெள்ளித் தண்டுகள் அல்லது வெங்காயம் போன்ற வீக்கங்கள் உள்ளனவா எனப் பார்க்கவும்.', 'Check whether affected tillers are failing to produce normal leaves or panicles.': 'பாதிக்கப்பட்ட தூர்கள் இயல்பான இலைகள் அல்லது கதிர்களை உருவாக்கத் தவறுகின்றனவா எனச் சரிபார்க்கவும்.', 'Record the number of affected hills and silver shoots in representative field areas.': 'பிரதிநிதித்துவ வயல் பகுதிகளில் பாதிக்கப்பட்ட நெல் குத்துகள் மற்றும் வெள்ளித் தண்டுகளின் எண்ணிக்கையைப் பதிவு செய்யவும்.', 'Check the crop growth stage and note the locations of affected patches.': 'பயிரின் வளர்ச்சி நிலையைக் கணித்து, பாதிக்கப்பட்ட திட்டுகளின் இடங்களைப் பதிவு செய்யவும்.', 'Confirm the symptoms with a local agricultural expert if identification is uncertain.': 'அடையாளம் குறித்து உறுதியில்லையெனில் உள்ளூர் வேளாண் நிபுணரிடம் அறிகுறிகளை உறுதிப்படுத்தவும்.', 'Continue field monitoring and record the percentage of affected tillers or silver shoots.': 'வயல் கண்காணிப்பைத் தொடர்ந்து, பாதிக்கப்பட்ட தூர்கள் அல்லது வெள்ளித் தண்டுகளின் சதவீதத்தைப் பதிவு செய்யவும்.', 'Compare observations with the locally applicable gall midge economic threshold.': 'கண்காணிப்பு முடிவுகளை உள்ளூருக்குப் பொருந்தும் கால் மிட்ஜ் பொருளாதார சேதநிலை வரம்புடன் ஒப்பிடவும்.', 'Remove and manage affected plant material only as advised by local crop protection guidance.': 'உள்ளூர் பயிர் பாதுகாப்பு வழிகாட்டுதலின்படி மட்டுமே பாதிக்கப்பட்ட தாவரப் பகுதிகளை அகற்றி மேலாண்மை செய்யவும்.', 'Monitor adult activity using suitable light traps.': 'பொருத்தமான ஒளிப் பொறிகளைப் பயன்படுத்தி முதிர்ந்த பூச்சிகளின் செயல்பாட்டைக் கண்காணிக்கவும்.', 'Conserve naturally occurring parasitoids and predators.': 'இயற்கையாகக் காணப்படும் ஒட்டுண்ணிகள் மற்றும் வேட்டையாடி உயிரினங்களைப் பாதுகாக்கவும்.', 'Review fertilizer and water management practices.': 'உர மேலாண்மை மற்றும் நீர் மேலாண்மை முறைகளை மறுபரிசீலனை செய்யவும்.', 'Seek extension advice if infestation continues to increase.': 'பாதிப்பு தொடர்ந்து அதிகரித்தால் வேளாண் விரிவாக்க ஆலோசனையைப் பெறவும்.', 'Choose locally recommended resistant or tolerant rice varieties for subsequent seasons.': 'அடுத்த பருவங்களுக்கு உள்ளூரில் பரிந்துரைக்கப்படும் எதிர்ப்புத் திறன் அல்லது தாங்கும் திறன் கொண்ட நெல் ரகங்களைத் தேர்ந்தெடுக்கவும்.', 'Remove alternate grass hosts and wild rice around fields where practical.': 'சாத்தியமான இடங்களில் வயல்களைச் சுற்றியுள்ள மாற்றுப் புல் புரவலன் தாவரங்களையும் காட்டு நெல்லையும் அகற்றவும்.', 'Plough promptly after harvest when recommended by local IPM guidance.': 'உள்ளூர் IPM வழிகாட்டுதல் பரிந்துரைக்கும் போது அறுவடைக்குப் பிறகு விரைவாக உழவும்.', 'Maintain balanced fertilizer application based on soil and crop requirements.': 'மண் மற்றும் பயிரின் தேவைகளின் அடிப்படையில் சமச்சீர் உரமிடலைப் பராமரிக்கவும்.', 'Continue integrated pest management and seasonal monitoring.': 'ஒருங்கிணைந்த பூச்சி மேலாண்மை மற்றும் பருவகால கண்காணிப்பைத் தொடரவும்.', 'Inspect young rice plants for abnormal central leaves, swelling near the shoot base and early silver shoot symptoms.': 'இளம் நெற்பயிர்களில் இயல்பற்ற நடு இலைகள், தண்டின் அடிப்பகுதியில் வீக்கம் மற்றும் ஆரம்பகட்ட வெள்ளித் தண்டு அறிகுறிகள் உள்ளனவா என ஆய்வு செய்யவும்.', 'Inspect representative hills for tubular galls. Record silver shoots and calculate the percentage of affected tillers.': 'பிரதிநிதித்துவ நெல் குத்துகளில் குழாய் வடிவ வீக்கங்கள் உள்ளனவா என ஆய்வு செய்யவும். வெள்ளித் தண்டுகளைப் பதிவு செய்து பாதிக்கப்பட்ட தூர்களின் சதவீதத்தைக் கணக்கிடவும்.', 'Reinspect the field for newly appearing silver shoots, record affected areas and assess crop development. Remember that an already formed gall does not become a normal productive tiller.': 'புதிதாகத் தோன்றும் வெள்ளித் தண்டுகளுக்காக வயலை மீண்டும் ஆய்வு செய்து, பாதிக்கப்பட்ட பகுதிகளைப் பதிவு செய்து பயிர் வளர்ச்சியை மதிப்பிடவும். ஏற்கனவே உருவான வீக்கம் இயல்பான விளைச்சல் தரும் தூராக மாறாது என்பதை நினைவில் கொள்ளவும்.', 'Brand information below is mapped to the detected rice pest. Manufacturer product information and online seller prices are reference data, not a substitute for the current container label or local agricultural advice.': 'கீழே உள்ள பிராண்ட் தகவல்கள் கண்டறியப்பட்ட நெல் பூச்சியுடன் தொடர்புடையவை. உற்பத்தியாளர் தயாரிப்பு விவரங்களும் இணைய விற்பனையாளர் விலைகளும் குறிப்புக்காக மட்டுமே; அவை தற்போதைய கொள்கலன் லேபிள் அல்லது உள்ளூர் வேளாண் ஆலோசனைக்கு மாற்றாகாது.', 'Use only if the current product container label confirms the crop-pest use, dose and safety directions. Online prices vary by seller and location.': 'தற்போதைய தயாரிப்பு கொள்கலன் லேபிளில் பயிர்-பூச்சி பயன்பாடு, அளவு மற்றும் பாதுகாப்பு வழிமுறைகள் உறுதிப்படுத்தப்பட்டால் மட்டுமே பயன்படுத்தவும். இணைய விலைகள் விற்பனையாளர் மற்றும் இடத்தைப் பொறுத்து மாறுபடும்.', 'Pack sizes and prices are not yet available for this brand.': 'இந்தப் பிராண்டிற்கான பேக் அளவுகளும் விலைகளும் இன்னும் கிடைக்கவில்லை.', "Do not substitute Fax prices for Fisto. Confirm Fisto's own pack sizes and local price.": 'Fisto தயாரிப்பிற்குப் பதிலாக Fax விலைகளைப் பயன்படுத்த வேண்டாம். Fisto-வின் சொந்த பேக் அளவுகளையும் உள்ளூர் விலையையும் உறுதிப்படுத்தவும்.', "Enter your field area and select a product. The calculator displays the manufacturer's published dose range where available. Pack cost is estimated only when matching pack prices are present in the database.": 'உங்கள் வயல் பரப்பளவை உள்ளிட்டு ஒரு தயாரிப்பைத் தேர்ந்தெடுக்கவும். கிடைக்கும் இடங்களில் உற்பத்தியாளர் வெளியிட்ட பயன்பாட்டு அளவு வரம்பை கணிப்பான் காட்டும். பொருந்தும் பேக் விலைகள் தரவுத்தளத்தில் இருந்தால் மட்டுமே பேக் செலவு கணக்கிடப்படும்.', 'Maximum published rate (conservative pack estimate)': 'வெளியிடப்பட்ட அதிகபட்ச அளவு (பாதுகாப்பான பேக் மதிப்பீடு)', 'Online seller prices are indicative snapshots, not MRP or guaranteed local prices. Confirm the current product label, registration, price and local suitability before purchase or application. Do not apply a pesticide based only on an AI prediction.': 'இணைய விற்பனையாளர் விலைகள் குறிப்பிட்ட நேரத்தில் காணப்பட்ட தோராயமான விலைகள் மட்டுமே; அவை அதிகபட்ச சில்லறை விலையோ உறுதியான உள்ளூர் விலையோ அல்ல. வாங்குவதற்கு அல்லது பயன்படுத்துவதற்கு முன் தற்போதைய தயாரிப்பு லேபிள், பதிவு, விலை மற்றும் உள்ளூர் பொருத்தத்தை உறுதிப்படுத்தவும். AI கணிப்பை மட்டும் அடிப்படையாகக் கொண்டு பூச்சிக்கொல்லியைப் பயன்படுத்த வேண்டாம்.', 'Manufacturer Page Reference Verify Current Pack Label': 'உற்பத்தியாளர் பக்கக் குறிப்பு – தற்போதைய பேக் லேபிளைச் சரிபார்க்கவும்', 'Price not found': 'விலை கிடைக்கவில்லை', 'Not confirmed for this brand. Quantity calculation is disabled.': 'இந்தப் பிராண்டிற்கான அளவு உறுதிப்படுத்தப்படவில்லை. அளவு கணக்கீடு முடக்கப்பட்டுள்ளது.', 'Not Added Current Brand Label Dose Not Confirmed': 'சேர்க்கப்படவில்லை – தற்போதைய பிராண்ட் லேபிளில் அளவு உறுதிப்படுத்தப்படவில்லை', 'Minimum published rate': 'வெளியிடப்பட்ட குறைந்தபட்ச அளவு', 'Immediate Action': 'உடனடி நடவடிக்கை', 'Short Term Action': 'குறுகியகால நடவடிக்கை', 'Long Term Action': 'நீண்டகால நடவடிக்கை', 'Early infestation': 'ஆரம்பகட்டப் பாதிப்பு', 'Increasing infestation': 'அதிகரிக்கும் பாதிப்பு', 'Low Model Score': 'மாதிரி மதிப்பெண் குறைவாக உள்ளது', 'Intermediate Model Score - Verify Prediction': 'நடுத்தர மாதிரி மதிப்பெண் – கணிப்பை உறுதிப்படுத்தவும்', 'Reference Information – Verify Before Use': 'குறிப்புத் தகவல் – பயன்படுத்துவதற்கு முன் சரிபார்க்கவும்'})


# Hindi Phase 1 additions: disease recommendation database coverage.
PHRASES.setdefault("hi", {}).update({'Fungal disease': 'फफूंदजनित रोग', 'Healthy / no disease detected': 'स्वस्थ / कोई रोग नहीं पाया गया', 'Bacterial disease': 'जीवाणुजनित रोग', 'Oomycete disease': 'ऊमाइसीट रोग', 'Viral disease': 'विषाणुजनित रोग', 'No disease indicated by classifier': 'मॉडल के अनुसार किसी रोग का संकेत नहीं मिला।', 'No clear disease symptoms identified by the image classifier.': 'छवि पहचान मॉडल को रोग के कोई स्पष्ट लक्षण नहीं मिले।', 'A reliable cost cannot be calculated until a locally available verified product, package size and current price are supplied.': 'स्थानीय रूप से उपलब्ध सत्यापित उत्पाद, पैक का आकार और वर्तमान कीमत मिलने तक विश्वसनीय लागत की गणना नहीं की जा सकती।', 'Image classification is a screening aid, not a laboratory diagnosis. Confirm symptoms and local conditions before treatment.': 'छवि वर्गीकरण केवल प्रारंभिक जाँच में सहायता करता है, यह प्रयोगशाला निदान नहीं है। उपचार से पहले लक्षणों और स्थानीय परिस्थितियों की पुष्टि करें।', 'No pesticide or fertilizer product, dose, mixing rate, spray interval, pre-harvest interval or re-entry interval is prescribed by this prototype. Confirm diagnosis and use only a product currently registered for this crop and disease in your location, following its label and local agricultural-extension advice.': 'यह प्रोटोटाइप किसी कीटनाशक या उर्वरक उत्पाद, मात्रा, मिश्रण अनुपात, छिड़काव अंतराल, कटाई-पूर्व प्रतीक्षा अवधि या खेत में दोबारा प्रवेश की अवधि की सलाह नहीं देता। निदान की पुष्टि करें और अपने क्षेत्र में इस फसल तथा रोग के लिए वर्तमान में पंजीकृत उत्पाद का ही उपयोग करें। उत्पाद के लेबल और स्थानीय कृषि विस्तार सलाह का पालन करें।', 'Olive-green to dark scabby lesions on leaves or fruit.': 'पत्तियों या फलों पर जैतूनी हरे से गहरे रंग के पपड़ीदार धब्बे दिखाई देते हैं।', 'Dark fruit rot, leaf spots or sunken branch cankers.': 'फलों में गहरे रंग की सड़न, पत्तियों पर धब्बे या शाखाओं पर धँसे हुए कैंकर दिखाई दे सकते हैं।', 'Orange-yellow leaf spots; raised structures may occur underneath.': 'पत्तियों पर नारंगी-पीले धब्बे दिखाई देते हैं; पत्ती की निचली सतह पर उभरी हुई संरचनाएँ हो सकती हैं।', 'White powdery growth on leaves or shoots; leaves may curl.': 'पत्तियों या नई शाखाओं पर सफेद चूर्ण जैसी परत दिखाई देती है; पत्तियाँ मुड़ सकती हैं।', 'Long, narrow, rectangular grey/tan lesions often bounded by leaf veins.': 'लंबे, पतले और आयताकार धूसर या हल्के भूरे धब्बे दिखाई देते हैं, जो अक्सर पत्ती की नसों से सीमित होते हैं।', 'Small raised reddish-brown pustules scattered on leaves.': 'पत्तियों पर छोटे, उभरे हुए लाल-भूरे फफोले बिखरे हुए दिखाई देते हैं।', 'Long cigar-shaped grey-green to tan lesions.': 'सिगार के आकार के लंबे धूसर-हरे से हल्के भूरे धब्बे दिखाई देते हैं।', 'Asymmetric blotchy leaf mottling, yellow shoots, small lopsided fruit or bitter fruit.': 'पत्तियों पर असममित धब्बेदार पीलापन, पीली नई शाखाएँ, छोटे असमान आकार के फल या कड़वे फल दिखाई दे सकते हैं।', 'Small water-soaked spots that darken; shot-hole leaves or fruit blemishes.': 'पानी से भीगे जैसे छोटे धब्बे बाद में गहरे हो जाते हैं; पत्तियों में छेद जैसे निशान या फलों पर दाग हो सकते हैं।', 'Small water-soaked leaf spots that turn brown; raised fruit lesions may occur.': 'पत्तियों पर पानी से भीगे जैसे छोटे धब्बे भूरे हो जाते हैं; फलों पर उभरे हुए घाव भी हो सकते हैं।', 'Brown leaf lesions often with concentric rings, commonly on older leaves.': 'पत्तियों पर भूरे घाव दिखाई देते हैं, जिनमें अक्सर गोलाकार छल्ले होते हैं; ये सामान्यतः पुरानी पत्तियों पर दिखते हैं।', 'Water-soaked dark lesions that expand rapidly; white growth may appear underneath in humid conditions.': 'पानी से भीगे जैसे गहरे धब्बे तेजी से फैलते हैं; नम परिस्थितियों में पत्ती की निचली सतह पर सफेद वृद्धि दिखाई दे सकती है।', 'Brown circular leaf lesions; berries may shrivel into dark mummies.': 'पत्तियों पर गोल भूरे घाव दिखाई देते हैं; अंगूर के दाने सिकुड़कर गहरे रंग के सूखे फल बन सकते हैं।', 'Tiger-stripe leaf symptoms, shoot decline or dark berry spots may occur.': 'पत्तियों पर बाघ जैसी धारियाँ, नई शाखाओं का कमजोर होना या फलों पर गहरे धब्बे दिखाई दे सकते हैं।', 'Angular brown leaf spots that may coalesce into blight.': 'पत्तियों पर कोणीय भूरे धब्बे दिखाई देते हैं, जो आपस में मिलकर झुलसा रोग बना सकते हैं।', 'Inspect new leaves and fruit regularly, especially after wet weather.': 'विशेषकर बारिश या गीले मौसम के बाद नई पत्तियों और फलों का नियमित निरीक्षण करें।', 'Reinspect leaves, fruit and branches during the season.': 'मौसम के दौरान पत्तियों, फलों और शाखाओं का दोबारा निरीक्षण करें।', 'Inspect new foliage after wet weather.': 'गीले मौसम या बारिश के बाद नई पत्तियों का निरीक्षण करें।', 'Check new growth every 7–10 days during active growth.': 'सक्रिय वृद्धि के दौरान हर 7–10 दिन में नई वृद्धि की जाँच करें।', 'Recheck upper leaves weekly.': 'ऊपरी पत्तियों की हर सप्ताह दोबारा जाँच करें।', 'Recheck leaves weekly in cool, humid conditions.': 'ठंडी और नम परिस्थितियों में पत्तियों की हर सप्ताह दोबारा जाँच करें।', 'Inspect lower leaves weekly.': 'निचली पत्तियों का हर सप्ताह निरीक्षण करें।', 'Recheck during routine scouting.': 'नियमित खेत निरीक्षण के दौरान दोबारा जाँच करें।', 'Recheck during weekly scouting.': 'साप्ताहिक खेत निरीक्षण के दौरान दोबारा जाँच करें।', 'Recheck during routine crop scouting.': 'फसल के नियमित निरीक्षण के दौरान दोबारा जाँच करें।', 'Continue routine monitoring': 'नियमित निगरानी जारी रखें।', 'Continue orchard monitoring': 'बाग का नियमित निरीक्षण जारी रखें।', 'Continue vineyard monitoring': 'अंगूर के बाग की नियमित निगरानी जारी रखें।', 'Continue field scouting': 'खेत का नियमित निरीक्षण जारी रखें।', 'Continue scouting': 'नियमित खेत निरीक्षण जारी रखें।', 'Continue monitoring': 'निगरानी जारी रखें।', 'Remove fallen infected leaves where permitted': 'जहाँ अनुमति हो, वहाँ गिरी हुई संक्रमित पत्तियों को हटा दें।', 'prune for airflow': 'हवा का अच्छा प्रवाह बनाए रखने के लिए छँटाई करें।', 'avoid prolonged leaf wetness.': 'पत्तियों को लंबे समय तक गीला रहने से बचाएँ।', 'Use locally recommended resistant cultivars': 'स्थानीय रूप से अनुशंसित रोग-प्रतिरोधी किस्मों का उपयोग करें।', 'maintain orchard sanitation.': 'बाग की स्वच्छता बनाए रखें।', 'Remove mummified fruit and infected dead wood where appropriate': 'जहाँ उचित हो, सूखे सिकुड़े हुए फल और संक्रमित सूखी लकड़ी हटा दें।', 'sanitize pruning tools.': 'छँटाई के औजारों को साफ और कीटाणुरहित करें।', 'Maintain orchard sanitation': 'बाग की स्वच्छता बनाए रखें।', 'avoid leaving dead wood and mummified fruit.': 'सूखी लकड़ी और सूखे सिकुड़े हुए फल बाग में न छोड़ें।', 'Confirm diagnosis': 'रोग की पहचान की पुष्टि करें।', 'seek local advice about alternate juniper/cedar hosts.': 'वैकल्पिक जुनिपर या सीडर पोषक पौधों के बारे में स्थानीय विशेषज्ञ से सलाह लें।', 'Choose locally suitable resistant cultivars': 'स्थानीय परिस्थितियों के अनुकूल रोग-प्रतिरोधी किस्में चुनें।', 'monitor during wet spring weather.': 'वसंत के नम मौसम में निगरानी रखें।', 'maintain suitable soil moisture and mulch': 'मिट्टी में उचित नमी बनाए रखें और मल्च का उपयोग करें।', 'maintain drainage and monitor foliage.': 'जल निकासी की उचित व्यवस्था रखें और पत्तियों की निगरानी करें।', 'Remove severely affected shoots where appropriate': 'जहाँ उचित हो, गंभीर रूप से प्रभावित नई शाखाओं को हटा दें।', 'improve canopy airflow': 'पौधों की छतरी में हवा का प्रवाह बेहतर करें।', 'avoid excess nitrogen.': 'नाइट्रोजन का अत्यधिक उपयोग न करें।', 'Maintain open canopy and balanced nutrition.': 'पौधों की छतरी खुली रखें और पोषण संतुलित बनाए रखें।', 'monitor upper leaves.': 'ऊपरी पत्तियों की निगरानी करें।', 'Confirm symptoms locally': 'स्थानीय स्तर पर लक्षणों की पुष्टि करें।', 'manage crop residue and rotation where recommended': 'जहाँ अनुशंसित हो, फसल अवशेषों का प्रबंधन करें और फसल चक्र अपनाएँ।', 'Use locally recommended tolerant hybrids': 'स्थानीय रूप से अनुशंसित सहनशील संकर किस्मों का उपयोग करें।', 'Confirm rust': 'रतुआ रोग की पुष्टि करें।', 'monitor severity and crop stage': 'रोग की गंभीरता और फसल की अवस्था पर नज़र रखें।', 'use local extension thresholds for intervention decisions.': 'उपाय करने का निर्णय लेने के लिए स्थानीय कृषि विस्तार विभाग द्वारा बताई गई सीमा का उपयोग करें।', 'Choose locally adapted resistant hybrids where available': 'जहाँ उपलब्ध हों, वहाँ स्थानीय परिस्थितियों के अनुकूल रोग-प्रतिरोधी संकर किस्में चुनें।', 'scout regularly.': 'नियमित रूप से खेत का निरीक्षण करें।', 'Confirm lesion pattern': 'धब्बों के स्वरूप की पुष्टि करें।', 'manage residue and rotate crops where suitable': 'जहाँ उपयुक्त हो, फसल अवशेषों का प्रबंधन करें और फसल चक्र अपनाएँ।', 'Use healthy seed tubers and tolerant varieties where available.': 'जहाँ उपलब्ध हों, स्वस्थ बीज कंद और सहनशील किस्मों का उपयोग करें।', 'Treat suspicion as urgent': 'संदेह होने पर इसे तात्कालिक स्थिति मानें।', 'avoid moving infected material': 'संक्रमित पौध सामग्री को एक स्थान से दूसरे स्थान पर न ले जाएँ।', 'contact local agricultural extension promptly.': 'तुरंत स्थानीय कृषि विस्तार अधिकारी से संपर्क करें।', 'Use clean planting material': 'रोगमुक्त रोपण सामग्री का उपयोग करें।', 'Use clean planting material and orchard sanitation.': 'रोगमुक्त रोपण सामग्री का उपयोग करें और बाग की स्वच्छता बनाए रखें।', 'Use clean transplants': 'स्वस्थ और रोगमुक्त पौधों का रोपण करें।', 'Rotate crops': 'फसल चक्र अपनाएँ।', 'rotate crops and manage infected residue.': 'फसल चक्र अपनाएँ और संक्रमित फसल अवशेषों का प्रबंधन करें।', 'avoid unnecessary sprays.': 'अनावश्यक छिड़काव से बचें।', 'Potato': 'आलू', 'Tomato': 'टमाटर', 'Apple': 'सेब', 'Maize': 'मक्का', 'Grape': 'अंगूर', 'Cherry': 'चेरी', 'Peach': 'आड़ू', 'Blueberry': 'ब्लूबेरी', 'Strawberry': 'स्ट्रॉबेरी', 'Bell pepper': 'शिमला मिर्च', 'Citrus (orange)': 'खट्टे फल (संतरा)'})

