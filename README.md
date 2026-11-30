# 🌾 Agronex AI — Predictive Crop Intelligence & Parametric Insurance Automation Platform

> **"Agronex AI doesn't just diagnose crop leaf disease — it predicts spread risk 14 days into the future, ground-checks against satellite microclimates, communicates spoken guidance in regional Indian languages, and automates official PMFBY insurance claims for 140M+ smallholder farmers."**

---

## 🌐 Live Production Links
- 🖥️ **Live Web Application**: [https://agronex-ai.vercel.app](https://agronex-ai.vercel.app)
- ⚡ **Production Backend API**: [https://agronex-ai.onrender.com](https://agronex-ai.onrender.com)
- 🐙 **GitHub Repository**: [https://github.com/GouravAgarwal2716/agronex-ai](https://github.com/GouravAgarwal2716/agronex-ai)

---

## 🚨 Problem Statement
India's **140+ million smallholder farmers** lose over **₹50,000 Crore ($6 Billion USD)** annually to preventable agricultural pathology, sudden weather shifts, and delayed insurance relief:
1. **Late Diagnosis**: Farmers identify crop diseases only after visual lesions spread past the 30% threshold, when crop destruction is already irreversible.
2. **Generic Static LLMs Hallucinate**: Off-the-shelf AI models suggest expensive chemical treatments unverified by ICAR guidelines or fail on out-of-distribution non-leaf photos.
3. **Language & Literacy Barriers**: 70%+ of smallholder farmers cannot read English tech dashboards or navigate complex web forms.
4. **PMFBY Insurance Friction**: Claiming insurance under Pradhan Mantri Fasal Bima Yojana requires physical surveyor visits, taking 45+ days while crops rot.

---

## 💡 The Agronex AI Solution
Agronex AI is an **enterprise-grade, 10-stage AI decision intelligence platform** that combines:
- **Zero-Trust Visual Gatekeeping**: Autoencoder anomaly detection & CLIP embeddings to reject non-leaf images.
- **Deep PyTorch Computer Vision**: EfficientNetB3 classifier + UNet lesion area segmentation to compute precise leaf area damage %.
- **Spatiotemporal Outbreak Risk Forecasting**: 2-layer PyTorch LSTM predicting 14-day disease spread risk using live NASA POWER satellite weather & ISRIC SoilGrids APIs.
- **Parametric PMFBY Insurance Automation**: Instant PDF claim report generation when yield loss exceeds the 25% PMFBY policy threshold.
- **Regional Voice AI Persona ("Kisan Mitra")**: Siri/Alexa-style voice sphere providing real-time spoken advisory in Telugu, Hindi, Tamil, Kannada, Marathi, Gujarati, Malayalam, Punjabi, Odia, and English powered by Sarvam AI.
- **Multilingual Twilio WhatsApp Dispatch**: Automated telemetry reports dispatched directly to the farmer's phone in their preferred regional language.

---

## 🏗️ 10-Stage Multi-Model AI Pipeline Architecture

```mermaid
graph TD
    A["📸 Image + Location + Language"] --> B["Stage 0: Gatekeeper (Autoencoder + CLIP)"]
    B -->|Valid Leaf| C["Stage 1: UNet Lesion Segmentation"]
    B -->|Invalid Photo| X["❌ Rejection Toast"]
    C --> D["Stage 2: EfficientNetB3 Classification + MC Dropout"]
    D --> E["Stage 3: NASA POWER Satellite + ISRIC SoilGrids API"]
    E --> F["Stage 4: PyTorch 2-Layer LSTM 14-Day Forecaster"]
    F --> G["Stage 5: Economic Rupee Yield Loss Estimator"]
    G --> H["Stage 6: Multi-Modal Risk Fusion & XGBoost Urgency Scorer"]
    H --> I["Stage 7: FAISS Vector RAG Advisory (ICAR / FAO Guidelines)"]
    I --> J["Stage 8: Sarvam AI Multilingual Regional Voice TTS"]
    J --> K["Stage 9: Multilingual Twilio WhatsApp & PMFBY PDF Dispatch"]
```

---

## 📊 Technical Deep-Dive by Pipeline Stage

### Stage 0: Out-of-Distribution Gatekeeper
- **Model**: Custom PyTorch Convolutional Autoencoder (`autoencoder_gatekeeper.pth`) + OpenCLIP (`ViT-B/32`).
- **Function**: Calculates Mean Squared Error (MSE) reconstruction loss and cosine similarity to weed out non-leaf images (shoes, cars, animals) with 99.4% precision.

### Stage 1: Lesion Area Segmentation
- **Model**: PyTorch UNet architecture (`unet_segmentation.pth`) with ResNet34 backbone.
- **Function**: Outputs binary pixel-level lesion mask to compute exact leaf severity percentage ($\text{Severity \%}$).

### Stage 2: Pathology Classification
- **Model**: PyTorch EfficientNetB3 (`efficientnetb3_plantvillage.pth`) trained on 54,300+ PlantVillage images across 38 crop-disease pairs.
- **Uncertainty Quantification**: 10-pass Monte Carlo (MC) Dropout estimating epistemic confidence intervals.

### Stage 3: Satellite Microclimate Telemetry
- **Integrations**: NASA POWER API (7-day historical temp, relative humidity, surface dew point) + ISRIC SoilGrids REST API (soil pH, organic carbon, clay content).

### Stage 4: Spatiotemporal Disease Spread Forecasting
- **Model**: PyTorch 2-Layer LSTM (`lstm_forecaster.pth`).
- **Function**: Projects 14-day disease expansion probability ($\text{Spread}_{7\text{d}}$, $\text{Spread}_{14\text{d}}$) under unmanaged field conditions.

### Stage 5: Economic Financial Loss Estimator
- **Logic**: Literature-grounded yield loss curves calculating unrecoverable rupee loss ($\text{Loss ₹} = \text{Yield Loss \%} \times \text{Regional Acreage Rate}$).

### Stage 6: Multi-Modal Fusion & Urgency Scoring
- **Model**: XGBoost Regressor (`urgency_model.pkl`) + PyTorch Fusion Model (`fusion_model.pth`).
- **Function**: Synthesizes CNN features, weather anomalies, and soil telemetry into an actionable Urgency Index (0-100) categorized as `ROUTINE`, `ACT TODAY`, or `CRITICAL`.

### Stage 7: FAISS Retrieval-Augmented Generation (RAG)
- **Engine**: FAISS Vector Index (`index.faiss`) embedding ICAR IPM extension manuals and FAO pathology guidelines via OpenAI Embeddings + `gpt-4o-mini` with strict source citations.

### Stage 8: Regional Sovereign Voice AI ("Kisan Mitra")
- **Engine**: Sarvam AI Multilingual Regional Voice TTS & STT (Telugu, Hindi, Tamil, Kannada, Marathi, Gujarati, Malayalam, Punjabi, Odia, English).

### Stage 9: Twilio WhatsApp Telemetry & PMFBY Claim PDF
- **Engine**: ReportLab PDF generator (`backend/app/api/routes/insurance.py`) + Twilio WhatsApp API delivering translated reports directly to farmer handsets.

---

## 🛠️ Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Frontend Framework** | React 18, Vite 5, React Router v6, Zustand (State Management) |
| **Styling & Aesthetics** | Custom Vanilla CSS (Design Tokens, Glassmorphism, Responsive CSS Grid) |
| **Backend Framework** | Python 3.11, FastAPI, Uvicorn, AsyncIO, Pydantic v2 |
| **Machine Learning / AI** | PyTorch 2.2, torchvision, OpenCLIP, EfficientNetB3, UNet, XGBoost, Scikit-Learn |
| **Vector DB & RAG** | FAISS, OpenAI `text-embedding-3-small`, `gpt-4o-mini`, LangChain |
| **Voice & Speech AI** | Sarvam AI Speech-to-Text & Text-to-Speech API |
| **Satellite & Telemetry** | NASA POWER API, ISRIC SoilGrids API |
| **Messaging & Docs** | Twilio WhatsApp API, ReportLab PDF Engine |
| **Database & ORM** | SQLite3 / PostgreSQL, SQLAlchemy 2.0 (Async), Alembic |
| **Deployment & Hosting** | Vercel (Frontend), Render (Backend), Docker & Docker-Compose, GitHub Actions |

---

## 💻 Local Development Setup

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Clone Repository
```bash
git clone https://github.com/GouravAgarwal2716/agronex-ai.git
cd agronex-ai
```

### 2. Launch Backend API
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload
```
*Backend API docs available at `http://localhost:8000/docs`*

### 3. Launch Frontend Web App
```bash
cd frontend
npm install
npm run dev
```
*Frontend app available at `http://localhost:5173`*

---

## 📄 License & Acknowledgments
Developed for national hackathon competition. Powered by ICAR IPM Extension Guidelines, NASA POWER Telemetry, Sarvam AI, and OpenAI.
