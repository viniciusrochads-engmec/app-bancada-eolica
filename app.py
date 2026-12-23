import os
import tempfile
import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Configuração da Página e Identidade Visual UFCIRJ
# ---------------------------------------------------------------------------
LOGO_PATH = "UFCIRJcolorida.png"

st.set_page_config(
    page_title="Laboratório Eólico | UFCIRJ",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else None,
    layout="wide",
)

# CSS personalizado com a paleta da UFCIRJ (#003B71 e #00839B)
st.markdown(
    """
    <style>
    /* Limpeza do visual padrão */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background-color: transparent !important;}

    /* Banner superior */
    .ufci-banner {
        background: linear-gradient(135deg, #003B71 0%, #00839B 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 14px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 6px 18px rgba(0, 59, 113, 0.14);
    }
    .ufci-banner h1 {
        color: white !important;
        margin: 0 0 0.25rem 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .ufci-banner p {
        color: rgba(255, 255, 255, 0.88);
        margin: 0;
        font-size: 0.98rem;
    }

    /* Abas estilizadas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #E6EDF3;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 600;
        color: #003B71;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #00839B !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
    }

    /* Cartões de métrica */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-left: 4px solid #00839B;
        padding: 12px 16px;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0, 59, 113, 0.05);
    }

    /* Sidebar limpa */
    section[data-testid="stSidebar"] {
        border-right: 1px solid #DCE5EC;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar com Logo UFCIRJ
# ---------------------------------------------------------------------------
with st.sidebar:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, use_container_width=True)
    else:
        st.markdown("### **UFCIRJ**")

    st.markdown("---")
    st.markdown("#### Parâmetros da Bancada")
    raio_m = st.number_input("Raio do rotor R (m)", min_value=0.01, value=0.25, step=0.01)
    usar_vento = st.toggle("Informar velocidade do vento (TSR)", value=False)
    vento_ms = 0.0
    if usar_vento:
        vento_ms = st.number_input("Velocidade do vento V (m/s)", min_value=0.1, value=4.0, step=0.1)

    st.markdown("---")
    st.caption(
        "**Laboratório Didático de Energia Eólica**\n\n"
        "Projeto de Extensão — UFCIRJ\n"
        "Engenharia Mecânica"
    )

# ---------------------------------------------------------------------------
# Cabeçalho Principal
# ---------------------------------------------------------------------------
col_logo, col_banner = st.columns([1, 5], vertical_alignment="center")
with col_logo:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, use_container_width=True)
with col_banner:
    st.markdown(
        """
        <div class="ufci-banner">
            <h1>Bancada Eólica Didática</h1>
            <p>Análise de rotação, curvas de potência e comparação experimental de rotores.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Abas do Aplicativo
# ---------------------------------------------------------------------------
aba_video, aba_curvas = st.tabs(["1. Medição de Rotação (RPM)", "2. Curvas Comparativas"])

# === ABA 1: VISÃO COMPUTACIONAL (OPENCV) ===
with aba_video:
    st.subheader("Extração de RPM por Vídeo")
    st.markdown(
        "Envie um vídeo curto da turbina em operação (com uma marcação de cor contrastante na ponta de **uma** pá) "
        "para calcular automaticamente a rotação média."
    )

    video_file = st.file_uploader("Selecione o vídeo do ensaio (.mp4, .mov, .avi)", type=["mp4", "mov", "avi"])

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

            col_cfg, col_img = st.columns([1, 2], gap="large")
            with col_cfg:
                with st.container(border=True):
                    st.markdown("**Ajuste da Leitura**")
                    st.caption(f"FPS detectado: **{fps:.1f}** | Total de frames: **{total_frames}**")
                    canal_cor = st.selectbox("Cor da marcação na pá", ["Vermelho", "Verde", "Azul", "Branco (Brilho)"])
                    roi_x = st.slider("Posição horizontal (%)", 0, 100, 50)
                    roi_y = st.slider("Posição vertical (%)", 0, 100, 20)
                    roi_tam = st.slider("Tamanho da janela (px)", 10, 100, 30)
                    limiar_pct = st.slider("Sensibilidade do pico (%)", 10, 95, 65)

                    cx, cy = int(w * roi_x / 100), int(h * roi_y / 100)
                    x1, x2 = max(0, cx - roi_tam), min(w, cx + roi_tam)
                    y1, y2 = max(0, cy - roi_tam), min(h, cy + roi_tam)

                    calcular = st.button("Calcular RPM", type="primary", use_container_width=True)

            with col_img:
                preview = frame_rgb.copy()
                cv2.rectangle(preview, (x1, y1), (x2, y2), (0, 131, 155), 4)
                st.image(preview, caption="Posicione o quadrado azul-ciano sobre o trajeto da marcação", use_container_width=True)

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

                acima = sinal_norm >= (limiar_pct / 100.0)
                bordas = np.where((acima[1:]) & (~acima[:-1]))[0] + 1
                picos = []
                for idx in bordas:
                    if not picos or (tempos[idx] - tempos[picos[-1]]) > 0.08:
                        picos.append(idx)

                st.markdown("#### Resultados da Leitura")
                if len(picos) >= 2:
                    periodos = np.diff(tempos[picos])
                    rpm_medio = 60.0 / np.mean(periodos)
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Rotação Média", f"{rpm_medio:.1f} RPM")
                    m2.metric("Passagens Detectadas", f"{len(picos)}")
                    if usar_vento and vento_ms > 0:
                        omega = 2 * np.pi * rpm_medio / 60.0
                        tsr = (omega * raio_m) / vento_ms
                        m3.metric("TSR Estimado", f"{tsr:.2f}")
                    else:
                        m3.metric("Velocidade Angular", f"{2 * np.pi * rpm_medio / 60.0:.2f} rad/s")
                else:
                    st.warning("Poucas passagens detectadas. Ajuste a posição da janela ou a sensibilidade.")

                fig, ax = plt.subplots(figsize=(9.5, 3.2), facecolor="#FFFFFF")
                ax.set_facecolor("#F8FAFC")
                ax.plot(tempos, sinal_norm, label="Sinal normalizado", color="#003B71", linewidth=1.8)
                if picos:
                    ax.scatter(tempos[picos], sinal_norm[picos], color="#00839B", s=45, label="Voltas detectadas", zorder=5)
                ax.axhline(limiar_pct / 100.0, color="#E07A5F", linestyle="--", linewidth=1.2, label="Limiar")
                ax.set_xlabel("Tempo (s)", color="#002B49")
                ax.set_ylabel("Intensidade", color="#002B49")
                ax.grid(True, linestyle="--", alpha=0.35)
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
                ax.legend(frameon=False)
                st.pyplot(fig)
        else:
            st.error("Não foi possível ler o vídeo enviado.")

# === ABA 2: CURVAS COMPARATIVAS ===
with aba_curvas:
    st.subheader("Comparação de Ensaios")
    st.markdown("Edite a tabela abaixo com os dados de cada configuração testada na bancada:")

    dados_exemplo = pd.DataFrame({
        "Configuração": [
            "Turbina 1 (3 pás)", "Turbina 1 (3 pás)", "Turbina 1 (3 pás)",
            "Turbina 2 (4 pás)", "Turbina 2 (4 pás)", "Turbina 2 (4 pás)",
        ],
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

        # Métricas rápidas de resumo
        c1, c2, c3 = st.columns(3)
        c1.metric("Potência Máxima", f"{df['Potência (mW)'].max():.1f} mW")
        c2.metric("Maior Rotação", f"{df['RPM'].max():.0f} RPM")
        c3.metric("Configurações", f"{df['Configuração'].nunique()}")

        st.markdown("")
        cores_ufci = ["#003B71", "#00839B", "#2A9D8F", "#E07A5F", "#457B9D"]
        fig2, ax2 = plt.subplots(figsize=(9.5, 4.6), facecolor="#FFFFFF")
        ax2.set_facecolor("#F8FAFC")

        for i, (nome, grupo) in enumerate(df.groupby("Configuração")):
            grupo_ord = grupo.sort_values(by=eixo_x)
            cor = cores_ufci[i % len(cores_ufci)]
            ax2.plot(grupo_ord[eixo_x], grupo_ord["Potência (mW)"], marker="o", markersize=7, linewidth=2.4, color=cor, label=nome)

        ax2.set_xlabel(f"{eixo_x}" + (" (adimensional)" if eixo_x == "TSR" else ""), color="#002B49", fontweight="bold")
        ax2.set_ylabel("Potência Elétrica (mW)", color="#002B49", fontweight="bold")
        ax2.set_title(f"Curva Comparativa: Potência vs. {eixo_x}", color="#003B71", fontweight="bold", pad=12)
        ax2.grid(True, linestyle="--", alpha=0.4)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#DCE5EC")
        st.pyplot(fig2)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Baixar dados processados (.csv)",
            data=csv,
            file_name="ensaio_bancada_eolica_ufcirj.csv",
            mime="text/csv",
            type="primary",
        )
