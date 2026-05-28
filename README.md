# EdgeStress - Real-Time Stress Monitoring System

A real-time stress monitoring system that combines IoT sensors (ESP32 + MAX30102) with machine learning to detect and visualize stress levels based on physiological data.

## 📊 Dashboard

![Dashboard View 1](Dashboard1.png)
*Real-time stress monitoring with live sensor data and stress index visualization*

![Dashboard View 2](Dashboard2.png)
*Comprehensive analytics including trend analysis and wellness features*

## 🎯 Project Overview

EdgeStress is an end-to-end stress detection system that:
- **Captures** real-time physiological data (GSR, Heart Rate, HRV) using ESP32 and MAX30102 sensors
- **Processes** sensor data through a machine learning model (Random Forest Classifier)
- **Visualizes** stress levels through an interactive web dashboard
- **Provides** wellness features including breathing exercises, jokes, and AI-powered stress reduction tips

The system uses edge computing principles where the ESP32 microcontroller collects sensor data and sends it to a Flask backend for ML inference and real-time visualization via WebSockets.

## 🏗️ Architecture

```
┌─────────────────┐
│   ESP32 + MAX   │  ← Hardware Layer (Sensor Data Collection)
│   30102 Sensor  │     • GSR (Galvanic Skin Response)
│                 │     • BPM (Heart Rate)
│                 │     • HRV (Heart Rate Variability)
└────────┬────────┘
         │ WiFi/HTTP
         ▼
┌─────────────────┐
│  Flask Backend  │  ← Application Layer
│   + SocketIO    │     • Real-time data processing
│                 │     • ML model inference
│                 │     • WebSocket communication
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌─────────┐ ┌──────────────┐
│   ML    │ │  Web Client  │  ← Presentation Layer
│  Model  │ │  Dashboard   │     • Live visualization
│ (RF)    │ │  (HTML/JS)   │     • Trend analysis
└─────────┘ └──────────────┘     • Wellness features
```

### Data Flow
1. **Sensor Layer**: ESP32 reads GSR from analog pin and heart metrics from MAX30102
2. **Transmission**: Data sent via HTTP POST to Flask server every 2 seconds
3. **Processing**: Flask backend buffers readings, computes averages, and runs ML inference
4. **Prediction**: Random Forest model classifies stress level (Low/Normal/High) with confidence score
5. **Broadcasting**: Results pushed to web clients via SocketIO for real-time updates
6. **Logging**: All readings stored in CSV for historical analysis and trend visualization

## 🛠️ Tech Stack

### Hardware
- **ESP32** - WiFi-enabled microcontroller
- **MAX30102** - Pulse oximeter and heart rate sensor
- **GSR Sensor** - Galvanic skin response measurement

### Backend
- **Python 3.x** - Core programming language
- **Flask** - Web framework
- **Flask-SocketIO** - Real-time bidirectional communication
- **scikit-learn** - Machine learning (Random Forest Classifier)
- **pandas** - Data manipulation and analysis
- **NumPy** - Numerical computing

### Frontend
- **HTML5/CSS3** - Structure and styling
- **JavaScript (Vanilla)** - Client-side logic
- **Socket.IO Client** - Real-time data updates
- **Chart.js** (implied) - Data visualization

### Machine Learning
- **Algorithm**: Random Forest Classifier (300 estimators, max_depth=10)
- **Features**: GSR (normalized 0-1.5), BPM (40-130 range)
- **Classes**: Low, Normal, High stress levels
- **Preprocessing**: StandardScaler for feature normalization
- **Validation**: 80/20 train-test split with stratification

### APIs & Services
- **OpenRouter API** - AI-powered wellness tips (optional)
- **JokeAPI** - Stress relief through humor

## 📋 Implementation Details

### 1. Data Collection (ESP32)
```cpp
- Samples GSR at 34 (analog pin)
- Reads IR values from MAX30102 for heart rate detection
- Calculates BPM using inter-beat intervals (IBI)
- Computes HRV as standard deviation of IBI
- Sends JSON payload every 2 seconds
```

### 2. Machine Learning Pipeline
```python
# Training (create_model.py)
- Synthetic dataset generation (2000 samples)
- Feature engineering: GSR + BPM
- Random Forest with balanced class weights
- Model evaluation with confusion matrix
- Artifacts saved: model.pkl, scaler.pkl, label_encoder.pkl

# Inference (app.py)
- 5-reading buffer for smoothing
- Hybrid prediction: 70% ML model + 30% physiological heuristics
- Stress index: 0-100 scale
- Classification: <40 Low, 40-70 Normal, >70 High
```

### 3. Real-Time Dashboard
```javascript
- WebSocket connection for live updates
- Animated stress gauge (0-100)
- Live sensor readings display
- Hourly trend charts
- Breathing exercise timer
- Wellness features (jokes, AI tips)
- Log download functionality
```

## 🚀 Steps to Run

### Prerequisites
- Python 3.8+
- ESP32 with Arduino IDE
- MAX30102 sensor module
- GSR sensor module
- WiFi network

### 1. Hardware Setup
```bash
# Connect sensors to ESP32:
- MAX30102: SDA → GPIO21, SCL → GPIO22, VCC → 3.3V, GND → GND
- GSR Sensor: Signal → GPIO34, VCC → 3.3V, GND → GND
```

### 2. Configure ESP32
```cpp
// Edit Stress.ino
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* serverUrl = "http://YOUR_SERVER_IP:5000/data";

// Upload to ESP32 using Arduino IDE
```

### 3. Backend Setup
```bash
# Clone the repository
git clone https://github.com/ElwinGonsalves/EdgeStress.git
cd EdgeStress

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install flask flask-socketio pandas numpy scikit-learn matplotlib seaborn requests

# Generate synthetic training data
python generate_dataset.py

# Train the ML model
python create_model.py

# (Optional) Configure OpenRouter API for AI tips
# Create .env file:
echo "OPENROUTER_API_KEY=your_api_key_here" > .env
echo "OPENROUTER_MODEL=gpt-4o-mini" >> .env
```

### 4. Run the Application
```bash
# Start Flask server
python app.py

# Server will start on http://0.0.0.0:5000
# Access dashboard at http://localhost:5000
```

### 5. Start Monitoring
1. Open the dashboard in your browser
2. Place your finger on the MAX30102 sensor
3. Ensure good contact for accurate readings
4. Watch real-time stress levels update every 2 seconds

## 📁 Project Structure
```
EdgeStress/
├── app.py                      # Flask backend + SocketIO server
├── create_model.py             # ML model training script
├── generate_dataset.py         # Synthetic data generation
├── Stress.ino                  # ESP32 firmware
├── .env                        # Environment variables (API keys)
├── data/
│   ├── stress_data.csv        # Training dataset
│   └── logs.csv               # Historical sensor readings
├── model/
│   ├── stress_model.pkl       # Trained Random Forest model
│   ├── scaler.pkl             # Feature scaler
│   ├── label_encoder.pkl      # Label encoder
│   ├── confusion_matrix.png   # Model evaluation
│   ├── feature_importance.png # Feature analysis
│   └── classification_report.txt
├── logs/
│   ├── logs.csv               # Real-time logging
│   └── analysis_outputs/      # Analysis results
├── static/
│   ├── style.css              # Dashboard styling
│   ├── script.js              # Client-side logic
│   ├── ambient1.mp3           # Relaxation audio
│   └── calm_loop.mp3          # Background music
├── templates/
│   └── index.html             # Dashboard UI
├── Dashboard1.png             # Dashboard screenshot
└── Dashboard2.png             # Dashboard screenshot
```

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve dashboard HTML |
| `/data` | POST | Receive sensor data from ESP32 |
| `/get_data` | GET | Retrieve current stress metrics |
| `/trend` | GET | Get hourly stress trends (all-time) |
| `/today_trend` | GET | Get today's hourly stress trends |
| `/download_logs` | GET | Download complete log CSV |
| `/api/joke` | GET | Fetch random joke for stress relief |
| `/api/ai-tip` | POST | Get AI-powered wellness tip |

## 📊 Model Performance
```
Accuracy: ~85-90% (on synthetic data)
Features: GSR, BPM
Classes: Low, Normal, High
Training: 1600 samples (balanced)
Testing: 400 samples
```

## 🎨 Features

### Real-Time Monitoring
- Live stress index (0-100 scale)
- Current GSR, BPM, HRV readings
- Color-coded stress level indicator
- Timestamp for each reading

### Analytics
- Hourly stress trend visualization
- Historical data logging
- Downloadable CSV reports
- Confusion matrix and feature importance

### Wellness Tools
- Guided breathing exercises (4-4-4 technique)
- Random jokes for mood lifting
- AI-powered stress reduction tips
- Calming background audio

## 🔮 Future Enhancements
- [ ] Mobile app integration
- [ ] Multi-user support with authentication
- [ ] Long-term stress pattern analysis
- [ ] Integration with wearable devices
- [ ] Personalized stress reduction recommendations
- [ ] Cloud deployment (AWS/Azure)
- [ ] Real-time alerts for high stress levels

## 📝 License
This project is open source and available under the MIT License.

## 👤 Author
**Elwin Gonsalves**
- GitHub: [@ElwinGonsalves](https://github.com/ElwinGonsalves)

## 🙏 Acknowledgments
- MAX30102 library by SparkFun
- Flask and Flask-SocketIO communities
- scikit-learn for ML capabilities
- OpenRouter for AI integration

---

**Note**: This system is for educational and research purposes only. It is not a medical device and should not be used for clinical diagnosis or treatment decisions.
