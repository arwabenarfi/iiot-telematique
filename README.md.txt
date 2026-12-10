# Supervision I-IoT : Détection Prédictive de Défauts de Roulements (CWRU)

Système complet de télémétrie industrielle (I-IoT) dédié à la surveillance vibratoire en temps réel d'un roulement mécanique et à la détection prédictive d'un défaut de bague externe (**BPFO ≈ 107,4 Hz**) à partir des jeux de données expérimentaux du *Case Western Reserve University (CWRU) Bearing Data Center*.

---

## 1. Architecture du Système (5 Couches)

1. **Couche 1 — Acquisition & Émulation Capteur (`simulator/simulator.py`) :**
   - Émulation d'un nœud capteur vibratoire sans fil à partir des signaux accélérométriques CWRU échantillonnés à **Fs = 12 kHz** (`data/97.mat` pour le régime sain, `data/130.mat` pour le défaut de bague externe de 0,007 pouce).
   - Découpage du signal en fenêtres de 4 000 échantillons et fragmentation en 200 trames de 20 échantillons encodées en Base64 au format JSON ChirpStack (`DevEUI: 0102030405060708`).
2. **Couche 2 — Réseau LPWAN LoRaWAN (`chirpstack-docker/`) :**
   - Infrastructure LoRaWAN conteneurisée via Docker Compose :
     - `chirpstack-docker-chirpstack-1` (Serveur réseau/applicatif LoRaWAN : port `8081`)
     - `chirpstack-docker-chirpstack-rest-api-1` (API REST : port `8090`)
     - `chirpstack-docker-chirpstack-gateway-bridge-1` (`1700/udp`) & `basicstation-1` (`3001/tcp`)
     - `chirpstack-docker-postgres-1` (`5432/tcp`) & `chirpstack-docker-redis-1` (`6379/tcp`)
3. **Couche 3 — Transport & Broker MQTT (`chirpstack-docker-mosquitto-1`) :**
   - Broker MQTT Eclipse Mosquitto exposé sur `localhost:1883` (`topic: application/93971349-661c-4d10-b0b8-fe85ea3f5416/device/0102030405060708/event/up`).
4. **Couche 4 — Traitement du Signal, Moteur de Règles & Stockage (`processing/`) :**
   - `subscriber.py` : Souscription au broker MQTT, réassemblage des 200 fragments par fenêtre et enregistrement des indicateurs et spectres dans la base de données locale SQLite (`iiot.db`).
   - `features.py` : Extraction des indicateurs temporels (**RMS**, **Facteur de crête**, **Kurtosis**) et fréquentiels (**FFT** et **spectre d'enveloppe par transformée de Hilbert** ciblant la fréquence caractéristique BPFO).
   - `rules.py` : Moteur de décision combinant un **filtrage par hystérésis** (`high=0.0025`, `low=0.0015`) et une **fenêtre glissante** (`k=3` détections sur `n=5` fenêtres consécutives) pour éliminer les fausses alertes.
5. **Couche 5 — Supervision & Visualisation Temps Réel (`dashboard/app.py`) :**
   - Tableau de bord web interactif développé avec **Streamlit** (actualisation automatique toutes les 2 secondes) : état global du système (Normal / Alarme), métriques instantanées, évolution temporelle des indicateurs, spectre d'enveloppe FFT et journal horodaté des alarmes.

---

## 2. Prérequis et Installation

- **Docker Desktop** (avec la stack `chirpstack-docker` active)
- **Python 3.10+** (validé sous Python 3.15)

### Installation des dépendances Python
Depuis la racine du projet (`iiot-telematique/`), installez les bibliothèques listées dans `requirements.txt` :
```bash
pip install -r requirements.txt