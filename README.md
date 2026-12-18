\# Smart Pest Detection and Treatment Recommendation System



An AI-powered plant health application that identifies plant diseases and agricultural pests using deep learning and provides treatment recommendations to support informed crop care.



\## Project Overview



The Smart Pest Detection and Treatment Recommendation System combines computer vision, deep learning, and recommendation logic to help users identify plant health problems.



The application uses trained ResNet-18 models for disease and pest classification and provides recommendations through a Flask-based web interface.



\## Key Features



\- \*\*Plant Disease Detection:\*\* Identifies plant diseases using a trained ResNet-18 model.

\- \*\*Pest Detection:\*\* Classifies agricultural pests using a separate ResNet-18 model.

\- \*\*Treatment Recommendations:\*\* Provides treatment suggestions based on detected diseases and pests.

\- \*\*Recommendation Engine:\*\* Supports product and treatment recommendation workflows.

\- \*\*Multilingual Support:\*\* Includes voice and language-related functionality.

\- \*\*User Interface:\*\* Flask-based web application with HTML, CSS, and JavaScript.

\- \*\*History and Analytics:\*\* Includes features for reviewing previous results and application activity.



\## Technologies Used



\- Python

\- Flask

\- PyTorch

\- Torchvision

\- ResNet-18

\- HTML, CSS, JavaScript

\- Pillow

\- Edge TTS



\## Project Structure



```text

smart-pest-system/

├── app.py

├── predict\_disease.py

├── predict\_pest.py

├── train\_disease.py

├── train\_pest.py

├── recommendation\_engine.py

├── pest\_recommendation\_engine.py

├── recommendation\_translator.py

├── rice\_product\_engine.py

├── history\_db.py

├── models/

│   ├── plant\_disease\_resnet18.pth

│   ├── pest\_resnet18.pth

│   ├── disease\_classes.json

│   └── pest\_classes.json

├── static/

│   ├── css/

│   └── js/

├── templates/

├── tests/

├── requirements.txt

└── README.md

```



\*Note: The actual repository contains additional training, evaluation, and recommendation scripts.\*



\## Installation and Setup



\### 1. Clone the repository



```bash

git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git

cd smart-pest-system

```



\### 2. Create a virtual environment



```bash

python -m venv .venv

```



Activate it on Windows:



```powershell

.venv\\Scripts\\activate

```



\### 3. Install dependencies



```bash

pip install -r requirements.txt

```



\### 4. Run the application



```bash

python app.py

```



Open the local URL displayed by Flask in your browser.



\## Model Architecture



The project uses ResNet-18, a convolutional neural network architecture, for image classification.



Separate trained model weights are maintained for:

\- Plant disease classification

\- Agricultural pest classification



The corresponding class-label JSON files are stored in the `models/` directory.



\## Dataset



The project uses plant and pest image datasets for model training and evaluation.



Dataset files are not included in this repository. Users must obtain the appropriate datasets separately and configure the training scripts accordingly.



\## Future Enhancements



\- Improve classification performance across diverse field conditions.

\- Expand pest and disease coverage.

\- Enhance multilingual recommendations.

\- Integrate additional agricultural knowledge sources.

\- Improve deployment and mobile accessibility.



\## Author



\*\*Shivani Ballani\*\*



B.Tech – Artificial Intelligence and Data Science



Alliance University



\- GitHub: https://github.com/Shivani160207

\- LinkedIn: https://www.linkedin.com/in/shivani-ballani-6b8a37318/



\---



\*Developed as an AI-based agricultural support project.\*

