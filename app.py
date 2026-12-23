import tempfile
import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Bancada Eólica Didática", page_icon="🌬️", layout="wide")

st.title("🌬️ Analisador de Bancada Eólica (Sem Tacômetro / Sem Anemômetro)")
st.markdown(
    "Suba um vídeo curto da pá girando para extrair o **RPM** automaticamente "
    "ou insira os pontos de ensaio para gerar curvas comparativas de **Potência vs. TSR / RPM**."
)

# ---------------------------------------------------------------------------
# Sidebar: Parâmetros do Ensaio
# ---------------------------------------------------------------------------
st.sidebar.header("⚙️ Parâmetros da Bancada")
raio_m = st.sidebar.number_input("Raio do rotor R (m)", min_value=0.01, value=0.25, step=0.01)
usar_vento = st.sidebar.checkbox("Tenho velocidade do vento (estimada ou medida)", value=False)
vento_ms = 0.0
if usar_vento:
    vento_ms = st.sidebar.number_input("Velocidade do vento V (m/s)", min_value=0.1, value=4.0, step=0.1)

st.sidebar.markdown("---")
st.sidebar.caption("Projeto: Laboratório Didático de Energia Eólica (UFCI/RJ)")

# ---------------------------------------------------------------------------
# Abas do Aplicativo
# ---------------------------------------------------------------------------
aba_video, aba_curvas = st.tabs(["🎥 1. Extrair RPM por Vídeo", "📈 2. Curvas Comparativas (Potência vs. TSR/RPM)"])

# === ABA 1: VISÃO COMPUTACIONAL (OPENCV) ===
with aba_video:
    st.subheader("Medição de RPM via Câmera (Fita Colorida na Pá)")
    st.info(
        "**Dica rápida:** cole um pedaço de fita de cor bem diferente do fundo (ex.: vermelha ou verde-limão) "
        "na ponta de **uma** das pás. Grave 5 a 10 segundos em câmera estável (60 fps ajuda a não borrar)."
    )

    video_file = st.file_uploader("Envie o vídeo (.mp4, .mov, .avi)", type=["mp4", "mov", "avi"])

    if video_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
            tmp.write(video_file.read())
            video_path = tmp.name

        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        ret, frame0 = cap.read()

        if ret:
            frame_rgb = cv2.cvtColor(frame0, cv2.COLOR_BGR2RGB)
            h, w, _ = frame_rgb.shape

            col_cfg, col_img = st.columns([1, 2])
            with col_cfg:
                st.write(f"**FPS detectado:** {fps:.1f} | **Frames:** {total_frames}")
                canal_cor = st.selectbox("Cor predominante da fita", ["Vermelho", "Verde", "Azul", "Brilho (Fita branca)"])
                roi_x = st.slider("Posição horizontal do ponto de leitura (%)", 0, 100, 50)
                roi_y = st.slider("Posição vertical do ponto de leitura (%)", 0, 100, 20)
                roi_tam = st.slider("Tamanho do quadrado de leitura (px)", 10, 100, 30)
                limiar_pct = st.slider("Sensibilidade do pico (%)", 10, 95, 65)

                cx, cy = int(w * roi_x / 100), int(h * roi_y / 100)
                x1, x2 = max(0, cx - roi_tam), min(w, cx + roi_tam)
                y1, y2 = max(0, cy - roi_tam), min(h, cy + roi_tam)

                calcular = st.button("🚀 Calcular RPM", type="primary")

            with col_img:
                preview = frame_rgb.copy()
                cv2.rectangle(preview, (x1, y1), (x2, y2), (255, 255, 0), 3)
                st.image(preview, caption="Posicione o quadrado amarelo onde a ponta da pá passa", use_container_width=True)

            if calcular:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                sinal = []
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    roi = frame[y1:y2, x1:x2]
                    if canal_cor == "Vermelho":
                        val = np.mean(roi[:, :, 2]) - 0.5 * (np.mean(roi[:, :, 1]) + np.mean(roi[:, :, 0]))
                    elif canal_cor == "Verde":
                        val = np.mean(roi[:, :, 1]) - 0.5 * (np.mean(roi[:, :, 2]) + np.mean(roi[:, :, 0]))
                    elif canal_cor == "Azul":
                        val = np.mean(roi[:, :, 0]) - 0.5 * (np.mean(roi[:, :, 1]) + np.mean(roi[:, :, 2]))
                    else:
                        val = np.mean(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY))
                    sinal.append(val)

                cap.release()
                sinal = np.array(sinal)
                tempos = np.arange(len(sinal)) / fps
                s_min, s_max = sinal.min(), sinal.max()
                sinal_norm = (sinal - s_min) / (s_max - s_min + 1e-9)

                # Detecção simples de cruzamentos acima do limiar
                acima = sinal_norm >= (limiar_pct / 100.0)
                bordas = np.where((acima[1:]) & (~acima[:-1]))[0] + 1
                # Filtra ruídos muito próximos (mínimo de 0.08 s entre voltas -> máx 750 RPM)
                picos = []
                for idx in bordas:
                    if not picos or (tempos[idx] - tempos[picos[-1]]) > 0.08:
                        picos.append(idx)

                if len(picos) >= 2:
                    periodos = np.diff(tempos[picos])
                    rpm_medio = 60.0 / np.mean(periodos)
                    st.success(f"**RPM Médio Estimado:** `{rpm_medio:.1f} RPM` ({len(picos)} passagens detectadas)")
                    if usar_vento and vento_ms > 0:
                        omega = 2 * np.pi * rpm_medio / 60.0
                        tsr = (omega * raio_m) / vento_ms
                        st.metric("Tip Speed Ratio (TSR) Estimado", f"{tsr:.2f}")
                else:
                    st.warning("Poucas passagens detectadas. Tente ajustar a posição do quadrado ou diminuir a sensibilidade.")

                fig, ax = plt.subplots(figsize=(9, 3))
                ax.plot(tempos, sinal_norm, label="Sinal normalizado", color="#0a84ff")
                if picos:
                    ax.scatter(tempos[picos], sinal_norm[picos], color="red", label="Voltas detectadas", zorder=5)
                ax.axhline(limiar_pct / 100.0, color="orange", linestyle="--", label="Limiar")
                ax.set_xlabel("Tempo (s)")
                ax.set_ylabel("Intensidade")
                ax.legend()
                st.pyplot(fig)
        else:
            st.error("Não foi possível ler o vídeo.")

# === ABA 2: CURVAS COMPARATIVAS ===
with aba_curvas:
    st.subheader("Comparação de Ensaios (Ex.: Turbina A vs. Turbina B)")
    st.write("Edite a tabela abaixo com os dados do multímetro e o RPM obtido na Aba 1:")

    dados_exemplo = pd.DataFrame({
        "Configuração": ["Turbina 1 (3 pás)", "Turbina 1 (3 pás)", "Turbina 1 (3 pás)", "Turbina 2 (4 pás)", "Turbina 2 (4 pás)", "Turbina 2 (4 pás)"],
        "RPM": [180, 260, 340, 150, 230, 300],
        "Tensão (V)": [1.2, 2.4, 3.1, 1.5, 2.7, 3.3],
        "Corrente (mA)": [80, 140, 110, 95, 160, 130],
    })

    df = st.data_editor(dados_exemplo, num_rows="dynamic", use_container_width=True)

    if not df.empty:
        df["Potência (mW)"] = df["Tensão (V)"] * df["Corrente (mA)"]
        df["Omega (rad/s)"] = 2 * np.pi * df["RPM"] / 60.0

        if usar_vento and vento_ms > 0:
            df["TSR"] = (df["Omega (rad/s)"] * raio_m) / vento_ms
            eixo_x = "TSR"
        else:
            eixo_x = "RPM"

        fig2, ax2 = plt.subplots(figsize=(9, 4.5))
        for nome, grupo in df.groupby("Configuração"):
            grupo_ord = grupo.sort_values(by=eixo_x)
            ax2.plot(grupo_ord[eixo_x], grupo_ord["Potência (mW)"], marker="o", linewidth=2, label=nome)

        ax2.set_xlabel(f"{eixo_x}" + (" (adimensional)" if eixo_x == "TSR" else ""))
        ax2.set_ylabel("Potência Elétrica (mW)")
        ax2.set_title(f"Curva Comparativa: Potência vs. {eixo_x}")
        ax2.grid(True, linestyle="--", alpha=0.5)
        ax2.legend()
        st.pyplot(fig2)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Baixar tabela limpa (.csv)",
            data=csv,
            file_name="ensaio_bancada_eolica.csv",
            mime="text/csv",
        )
