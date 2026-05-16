🫀 AI Heart Disease Prediction System

A full-stack AI-powered web application built using Flask and Machine Learning to predict the risk of heart disease based on patient medical data and ECG images. The system also includes doctor-patient management, authentication, and automated medical reports.

🚀 Features
🧠 Machine Learning-based heart disease prediction
📊 Risk classification (High Risk / Low Risk)
📈 Probability score for predictions
🩺 Doctor and Patient role-based system
👨‍⚕️ Patient management for doctors
📷 ECG image classification using Deep Learning (PyTorch)
📄 Automated medical report generation
🔐 Secure login and authentication system
💾 PostgreSQL database integration
📁 Patient history tracking system
🛠️ Tech Stack
Backend: Flask (Python)
Machine Learning: Scikit-learn, Joblib
Deep Learning: PyTorch, Torchvision
Database: PostgreSQL / SQLite
Frontend: HTML, CSS, JavaScript (Jinja templates)
Other: Pandas, NumPy
📂 Project Structure
heart-ai-project/
│
├── app.py
├── database.py
├── report.py
├── run.py
├── heart_model.pkl
├── scaler.pkl
├── resnet_ecg_model.pth
├── requirements.txt
│
├── templates/
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── scan.html
│   ├── report.html
│
├── static/
├── uploads/
⚙️ Installation & Setup
1. Clone repository
git clone https://github.com/your-username/heart-ai-project.git
cd heart-ai-project
2. Create virtual environment
python -m venv venv
3. Activate environment
venv\Scripts\activate   # Windows
source venv/bin/activate  # Mac/Linux
4. Install dependencies
pip install -r requirements.txt
5. Run application
python app.py
📊 How It Works
User logs in as Doctor or Patient
Patient enters medical vitals
ML model predicts heart disease risk
Optional ECG image is analyzed using deep learning
System generates risk report
Data is stored in database for history tracking
⚠️ Disclaimer

This project is for educational purposes only and should not be used as a replacement for professional medical diagnosis.

📌 Future Improvements
Deploy on cloud (Render / AWS)
Add real-time ECG streaming
Improve ML model accuracy
Add AI chatbot assistant
Mobile app version

👨‍💻 Author
KANAKAPUDI PRADEEP
