<div align="center">
  <img src="https://img.icons8.com/nolan/256/bank-building.png" alt="Logo" width="120" />
  <h1>OTC Compliance System</h1>
  <p>A robust, three-tier compliant system designed for reporting over-the-counter (OTC) trades to the Reserve Bank of India (RBI).</p>

  <p>
    <a href="#features">Features</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#usage">Usage</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=FastAPI&logoColor=white" alt="FastAPI">
    <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask">
    <img src="https://img.shields.io/badge/Docker-2CA5E0?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  </p>
</div>

<hr />

## 🌟 Overview

The **OTC Compliance System** is built to automatically regulate and track Over-The-Counter (OTC) banking transactions. It connects participating bank portals with a centralized Reserve Bank of India (RBI) server, ensuring seamless and compliant trade reporting with waterfall-logic Unique Trade Identifier (UTI) generation and shared LEI (Legal Entity Identifier) datasets.

---

## 🔥 Features

- 🏦 **Multi-Tier Architecture:** Two distinct simulated bank portals acting as clients, with a centralized RBI server.
- 🔐 **Unique Trade Identifier (UTI) Logic:** Precise and compliant UTI generation following strict RBI guidelines and the waterfall logic.
- 📦 **Containerized Deployment:** Powered by `docker-compose` for clean, consistent, and quick local multi-container development.
- 📊 **Shared Volume Integrity:** Centralized LEI database shared safely across bank portals.
- ⚡ **Responsive Web UIs:** Built with HTML/Vanilla CSS using best web design practices (glassmorphism, interactive layouts, secure sessions).

---

## 🏗️ Architecture

The setup consists of three primary components:

1. **Bank A Portal:** A FastAPI web client managing its respective side of an OTC transaction.
2. **Bank B Portal:** A FastAPI web client managing the counterparty's side.
3. **RBI Central Server:** A robust Flask backend handling the ultimate validation, UTI allocation, and reporting compliance.

---

## 🚀 Getting Started

### Prerequisites

Ensure you have the following installed on your machine:
- [Docker](https://www.docker.com/) & [Docker Compose](https://docs.docker.com/compose/)
- [Git](https://git-scm.com/)

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/hemanthhariharanmaddila-0809/Otc_compliance-system.git
   cd Otc_compliance-system
   ```

2. **Launch the compliance system:**
   Start all three services and mount the shared volume using Docker Compose:
   ```bash
   docker-compose up --build
   ```

3. **Access Services:**
   - **Bank A Portal:** [http://localhost:8001](http://localhost:8001)
   - **Bank B Portal:** [http://localhost:8002](http://localhost:8002)
   - **RBI Server:** [http://localhost:5000](http://localhost:5000)

---

## 💡 Usage

1. Open Bank A and Bank B on two different browser tabs.
2. Log into the simulated banking platforms.
3. Initiate a trade on one portal; it immediately attempts verification logic with the RBI server.
4. If logic complies and both entities have valid LEIs, a Unique Trade Identifier (UTI) is issued.

---

<div align="center">
  <i>Built with ❤️ for secure and compliant banking logic.</i>
</div>
