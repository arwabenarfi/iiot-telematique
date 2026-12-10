import json, sqlite3, time
import pandas as pd
import plotly.express as px
import streamlit as st
BPFO_HZ, SEUIL_BPFO = 107.4, 0.0025

st.set_page_config(page_title="Supervision I-IoT", layout="wide")
st.title("Supervision I-IoT : Analyse Vibratoire de Roulement (CWRU)")

# Option de rafraîchissement temps réel dans la barre latérale
auto_refresh = st.sidebar.checkbox("Actualisation temps réel (2s)", value=True)

def query(sql):
    try:
        db = sqlite3.connect("iiot.db", timeout=5)
        df = pd.read_sql(sql, db)
        db.close()
        return df
    except Exception:
        return pd.DataFrame()

df = query("SELECT * FROM measures ORDER BY ts DESC LIMIT 300")

if df.empty:
    st.info("En attente de données : lancez processing/subscriber.py puis simulator/simulator.py.")
else:
    df = df.sort_values("ts")
    df["time"] = pd.to_datetime(df["ts"], unit="s")
    last = df.iloc[-1]

    age = time.time() - last["ts"]
    if last["alarm"]:
        st.error("🚨 ALARME : anomalie de roulement détectée (kurtosis et/ou amplitude BPFO)")
    else:
        st.success("✅ État normal")
    if age > 15:
        st.warning(f"⚠️ Aucune donnée reçue depuis {age:.0f} s (émetteur ou liaison arrêtés ?)")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("RMS", f"{last['rms']:.3f}")
    c2.metric("Facteur de crête", f"{last['crest']:.2f}")
    c3.metric("Kurtosis", f"{last['kurt']:.2f}")
    c4.metric("Amplitude BPFO", f"{last['bpfo']:.4f}")
    c5.metric("Fenêtres reçues", len(df))

    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            px.line(df, x="time", y=["crest", "kurt"], title="Facteur de crête et Kurtosis"),
            use_container_width=True
        )
        st.plotly_chart(
            px.line(df, x="time", y="rms", title="Évolution du RMS"),
            use_container_width=True
        )
    with right:
                tab1, tab2 = st.tabs(["Spectre d'enveloppe", "FFT du signal brut"])
        for tab, table, title in [(tab1, "spectra", "Spectre d'enveloppe (BPFO ≈ 107.4 Hz)"),
                                  (tab2, "fft", "Spectre FFT du signal brut")]:
            with tab:
                sp = query(f"SELECT * FROM {table} ORDER BY ts DESC LIMIT 1")
                if not sp.empty:
                    f, a = json.loads(sp["f"][0]), json.loads(sp["a"][0])
                    fig = px.line(x=f, y=a, title=title,
                                  labels={"x": "Fréquence (Hz)", "y": "Amplitude"})
                    fig.add_vline(x=BPFO_HZ, line_dash="dash", line_color="red",
                                  annotation_text="BPFO")
                    st.plotly_chart(fig, use_container_width=True)

        fig2 = px.scatter(
            df, x="time", y="bpfo", color=df["alarm"].astype(str),
            labels={"color": "Alarme"},
            title="Anomalies dans le temps (Amplitude à la BPFO)",
            color_discrete_map={"0": "green", "1": "red"}
        )
        fig2.add_hline(y=SEUIL_BPFO, line_dash="dash", line_color="red", annotation_text="Seuil haut")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Historique des dernières alarmes")
    alarmes = df[df["alarm"] == 1][["time", "rms", "crest", "kurt", "bpfo"]]
    st.dataframe(alarmes.tail(20), use_container_width=True)

if auto_refresh:
    time.sleep(2)
    st.rerun()