import hashlib

import os

import tempfile

from datetime import datetime



import cv2

import matplotlib.pyplot as plt

import numpy as np

import pandas as pd

import streamlit as st



try:

    import gspread

    from google.oauth2.service_account import Credentials

    GSHEETS_DISPONIVEL = True

except ImportError:

    GSHEETS_DISPONIVEL = False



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

    #MainMenu {visibility: hidden;}

    footer {visibility: hidden;}

    header {background-color: transparent !important;}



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



    div[data-testid="stMetric"] {

        background-color: #FFFFFF;

        border: 1px solid #DCE5EC;

        border-left: 4px solid #00839B;

        padding: 12px 16px;

        border-radius: 10px;

        box-shadow: 0 2px 8px rgba(0, 59, 113, 0.05);

    }



    section[data-testid="stSidebar"] {

        border-right: 1px solid #DCE5EC;

    }

    </style>

    """,

    unsafe_allow_html=True,

)





# ---------------------------------------------------------------------------

# Funções de Integridade e Google Sheets

# ---------------------------------------------------------------------------

def gerar_hash_bytes(conteudo: bytes) -> str:

    return hashlib.sha256(conteudo).hexdigest()[:12].upper()





def gerar_assinatura_registro(payload: str) -> str:

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16].upper()





def conectar_gsheets():

    """Conecta à planilha do Google Sheets usando st.secrets, se configurado."""

    if not GSHEETS_DISPONIVEL:

        return None, "Bibliotecas gspread/google-auth não instaladas."

    if "gcp_service_account" not in st.secrets or "gsheet_url" not in st.secrets:

        return None, "Segredos do Google Sheets ainda não configurados (modo local ativo)."

    try:

        scopes = [

            "https://www.googleapis.com/auth/spreadsheets",

            "https://www.googleapis.com/auth/drive",

        ]

        creds = Credentials.from_service_account_info(

            dict(st.secrets["gcp_service_account"]), scopes=scopes

        )

        client = gspread.authorize(creds)

        spreadsheet = client.open_by_url(st.secrets["gsheet_url"])

        return spreadsheet, None

    except Exception as e:

        return None, f"Erro ao conectar ao Google Sheets: {e}"





def salvar_linha_gsheets(spreadsheet, nome_aba: str, cabecalhos: list, valores: list):

    """Adiciona uma linha na aba especificada, criando a aba se necessário."""

    if spreadsheet is None:

        return False

    try:

        try:

            ws = spreadsheet.worksheet(nome_aba)

        except gspread.WorksheetNotFound:

            ws = spreadsheet.add_worksheet(title=nome_aba, rows=1000, cols=len(cabecalhos))

            ws.append_row(cabecalhos)

        ws.append_row(["" if v is None else str(v) for v in valores])

        return True

    except Exception as e:

        st.warning(f"Salvo na sessão local, mas falhou ao gravar no Google Sheets: {e}")

        return False





spreadsheet, gsheets_status = conectar_gsheets()



# ---------------------------------------------------------------------------

# Estado de Sessão (Rastreabilidade)

# ---------------------------------------------------------------------------

if "evidencias_rpm" not in st.session_state:

    st.session_state["evidencias_rpm"] = []

if "registros_oficina" not in st.session_state:

    st.session_state["registros_oficina"] = []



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

    raio_m = st.number_input("Raio do rotor R (m)", min_value=0.01, value=0.20, step=0.01)

    usar_vento = st.toggle("Informar velocidade do vento (TSR)", value=True)

    vento_ms = 0.0

    if usar_vento:

        vento_ms = st.number_input(

            "Velocidade do vento V (m/s)",

            min_value=0.1,

            value=4.5,

            step=0.1,

            help="Referência do Laboratório de FETRANS: 4,5 m/s.",

        )



    st.markdown("---")

    if spreadsheet is not None:

        st.success("Google Sheets conectado.")

    else:

        st.caption(f"Armazenamento: Sessão local.\n\n_{gsheets_status}_")



    st.caption(

        "**Laboratório Didático de Energia Eólica**\n\n"

        "Projeto de Extensão — UFCIRJ\n"

        "Engenharia Mecânica\n\n"

        "Modo de integridade ativo: todos os registros exigem evidência vinculada."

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

            <p>Análise de rotação, curvas de potência e registro rastreável de ensaios e oficinas.</p>

        </div>

        """,

        unsafe_allow_html=True,

    )



# ---------------------------------------------------------------------------

# Abas do Aplicativo

# ---------------------------------------------------------------------------

aba_video, aba_curvas, aba_oficina = st.tabs([

    "1. Medição de Rotação (RPM)",

    "2. Curvas Comparativas",

    "3. Registro de Oficina e Medições",

])



# === ABA 1: VISÃO COMPUTACIONAL (OPENCV) + HASH DO VÍDEO ===

with aba_video:

    st.subheader("Extração de RPM por Vídeo")

    st.markdown(

        "Envie o vídeo do ensaio com marcação contrastante na ponta de **uma** pá. "

        "Cada análise validada gera um **ID e Hash SHA-256** que comprova a origem do RPM."

    )



    col_meta1, col_meta2 = st.columns(2)

    responsavel_video = col_meta1.text_input("Responsável pela coleta *", key="resp_video")

    config_video = col_meta2.selectbox(

        "Turbina / Configuração ensaiada",

        ["Turbina 1 (R = 0,10 m)", "Turbina 2 (R = 0,20 m)", "Turbina 3 (Vertical)"],

    )



    video_file = st.file_uploader("Selecione o vídeo do ensaio (.mp4, .mov, .avi)", type=["mp4", "mov", "avi"])



    if video_file is not None:

        video_bytes = video_file.getvalue()

        hash_video = gerar_hash_bytes(video_bytes)



        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:

            tmp.write(video_bytes)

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

                    st.caption(f"FPS: **{fps:.1f}** | Frames: **{total_frames}** | Hash: `{hash_video}`")

                    canal_cor = st.selectbox("Cor da marcação na pá", ["Vermelho", "Verde", "Azul", "Branco (Brilho)"])

                    roi_x = st.slider("Posição horizontal (%)", 0, 100, 50)

                    roi_y = st.slider("Posição vertical (%)", 0, 100, 20)

                    roi_tam = st.slider("Tamanho da janela (px)", 10, 100, 30)

                    limiar_pct = st.slider("Sensibilidade do pico (%)", 10, 95, 65)



                    cx, cy = int(w * roi_x / 100), int(h * roi_y / 100)

                    x1, x2 = max(0, cx - roi_tam), min(w, cx + roi_tam)

                    y1, y2 = max(0, cy - roi_tam), min(h, cy + roi_tam)



                    calcular = st.button("Calcular e Registrar RPM", type="primary", use_container_width=True)



            with col_img:

                preview = frame_rgb.copy()

                cv2.rectangle(preview, (x1, y1), (x2, y2), (0, 131, 155), 4)

                st.image(preview, caption="Posicione o quadrado azul-ciano sobre o trajeto da marcação", use_container_width=True)



            if calcular:

                if not responsavel_video.strip():

                    st.error("Informe o nome do responsável pela coleta antes de registrar.")

                else:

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

                    if len(picos) >= 3:

                        periodos = np.diff(tempos[picos])

                        rpm_medio = float(60.0 / np.mean(periodos))

                        omega = 2 * np.pi * rpm_medio / 60.0

                        tsr = (omega * raio_m) / vento_ms if (usar_vento and vento_ms > 0) else 0.0

                        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        id_evidencia = f"RPM-{len(st.session_state['evidencias_rpm']) + 1:03d}"



                        payload = f"{id_evidencia}|{agora}|{responsavel_video}|{config_video}|{hash_video}|{rpm_medio:.2f}"

                        assinatura = gerar_assinatura_registro(payload)



                        registro_rpm = {

                            "ID Evidência": id_evidencia,

                            "Data/Hora": agora,

                            "Responsável": responsavel_video.strip(),

                            "Configuração": config_video,

                            "RPM": round(rpm_medio, 1),

                            "TSR": round(tsr, 2) if usar_vento else None,

                            "Passagens": len(picos),

                            "Hash Vídeo": hash_video,

                            "Assinatura": assinatura,

                        }

                        st.session_state["evidencias_rpm"].append(registro_rpm)



                        # Grava no Google Sheets se conectado

                        salvar_linha_gsheets(

                            spreadsheet,

                            "Ensaios_RPM",

                            list(registro_rpm.keys()),

                            list(registro_rpm.values()),

                        )



                        m1, m2, m3, m4 = st.columns(4)

                        m1.metric("Rotação Média", f"{rpm_medio:.1f} RPM")

                        m2.metric("Passagens", f"{len(picos)}")

                        m3.metric("ID Registrado", id_evidencia)

                        m4.metric("TSR Estimado" if usar_vento else "Omega (rad/s)", f"{tsr:.2f}" if usar_vento else f"{omega:.2f}")

                        st.success(f"Evidência **{id_evidencia}** gravada com assinatura `{assinatura}`.")

                    else:

                        st.warning("Mínimo de 3 passagens não atingido. Ajuste a janela ou a sensibilidade.")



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



# === ABA 2: CURVAS COMPARATIVAS (APENAS DADOS COM EVIDÊNCIA) ===

with aba_curvas:

    st.subheader("Comparação de Ensaios Validados")

    evidencias = st.session_state["evidencias_rpm"]



    if not evidencias:

        st.info(

            "Nenhum ponto de rotação validado ainda. Para evitar dados sem origem comprovada, "

            "processe primeiro o vídeo do ensaio na **Aba 1 (Medição de Rotação)**."

        )

    else:

        st.markdown("Vincule as leituras de tensão e corrente a um **ID de Evidência** gerado na Aba 1:")

        df_ev = pd.DataFrame(evidencias)



        with st.form("form_curva_validada"):

            c1, c2, c3, c4 = st.columns(4)

            id_sel = c1.selectbox("ID de Evidência (Aba 1)", df_ev["ID Evidência"].tolist())

            tensao_v = c2.number_input("Tensão medida (V)", min_value=0.0, step=0.1)

            corrente_ma = c3.number_input("Corrente medida (mA)", min_value=0.0, step=1.0)

            foto_med = c4.file_uploader("Foto do multímetro (obrigatória) *", type=["png", "jpg", "jpeg"])

            add_ponto = st.form_submit_button("Vincular Medição ao ID", type="primary")



            if add_ponto:

                if foto_med is None:

                    st.error("Anexe a foto do multímetro/bancada para validar a medição elétrica.")

                else:

                    idx = df_ev.index[df_ev["ID Evidência"] == id_sel][0]

                    hash_foto = gerar_hash_bytes(foto_med.getvalue())

                    pot_mw = round(tensao_v * corrente_ma, 2)

                    st.session_state["evidencias_rpm"][idx]["Tensão (V)"] = tensao_v

                    st.session_state["evidencias_rpm"][idx]["Corrente (mA)"] = corrente_ma

                    st.session_state["evidencias_rpm"][idx]["Potência (mW)"] = pot_mw

                    st.session_state["evidencias_rpm"][idx]["Hash Foto"] = hash_foto



                    registro_completo = st.session_state["evidencias_rpm"][idx]

                    salvar_linha_gsheets(

                        spreadsheet,

                        "Curvas_Validadas",

                        list(registro_completo.keys()),

                        list(registro_completo.values()),

                    )

                    st.success(f"Medição vinculada à evidência **{id_sel}** (Hash Foto: `{hash_foto}`).")



        df_final = pd.DataFrame(st.session_state["evidencias_rpm"])

        st.dataframe(df_final, use_container_width=True)



        if "Potência (mW)" in df_final.columns and df_final["Potência (mW)"].notna().any():

            df_plot = df_final.dropna(subset=["Potência (mW)"])

            eixo_x = "TSR" if (usar_vento and df_plot["TSR"].notna().all()) else "RPM"



            cores_ufci = ["#003B71", "#00839B", "#2A9D8F", "#E07A5F", "#457B9D"]

            fig2, ax2 = plt.subplots(figsize=(9.5, 4.5), facecolor="#FFFFFF")

            ax2.set_facecolor("#F8FAFC")



            for i, (nome, grupo) in enumerate(df_plot.groupby("Configuração")):

                grupo_ord = grupo.sort_values(by=eixo_x)

                cor = cores_ufci[i % len(cores_ufci)]

                ax2.plot(grupo_ord[eixo_x], grupo_ord["Potência (mW)"], marker="o", markersize=7, linewidth=2.4, color=cor, label=nome)



            ax2.set_xlabel(f"{eixo_x}" + (" (adimensional)" if eixo_x == "TSR" else ""), color="#002B49", fontweight="bold")

            ax2.set_ylabel("Potência Elétrica (mW)", color="#002B49", fontweight="bold")

            ax2.set_title(f"Curva Comparativa Auditável: Potência vs. {eixo_x}", color="#003B71", fontweight="bold", pad=12)

            ax2.grid(True, linestyle="--", alpha=0.4)

            ax2.spines["top"].set_visible(False)

            ax2.spines["right"].set_visible(False)

            ax2.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#DCE5EC")

            st.pyplot(fig2)



            csv_ev = df_final.to_csv(index=False).encode("utf-8")

            st.download_button(

                label="Baixar ensaios auditáveis (.csv)",

                data=csv_ev,

                file_name="ensaios_rastreaveis_ufcirj.csv",

                mime="text/csv",

                type="primary",

            )



# === ABA 3: REGISTRO DE OFICINA E MEDIÇÕES (RASTREÁVEL / GOOGLE SHEETS) ===

with aba_oficina:

    st.subheader("Registro de Oficina e Medições Práticas")

    st.markdown(

        "Formulário interno para registrar atividades e medições realizadas em oficinas. "

        "Para impedir preenchimento aleatório, **é obrigatório anexar uma foto da bancada/medição** "

        "e informar o monitor responsável."

    )



    with st.form("form_oficina_rastreavel", clear_on_submit=True):

        c_id1, c_id2, c_id3 = st.columns(3)

        nome_grupo = c_id1.text_input("Identificação do aluno/grupo *")

        turma = c_id2.text_input("Turma / Série *")

        monitor = c_id3.text_input("Monitor / Responsável UFCIRJ *")



        escola = st.text_input("Instituição / Escola *", value="CEFET/RJ — Nova Iguaçu")

        turbina_testada = st.selectbox(

            "Turbina observada",

            ["Turbina 1 (R = 0,10 m)", "Turbina 2 (R = 0,20 m)", "Turbina 3 (Vertical)"],

        )



        m1, m2, m3 = st.columns(3)

        led_estado = m1.selectbox("LED acionado", ["Nenhum", "Vermelho", "Branco"])

        v_med = m2.number_input("Tensão observada (V)", min_value=0.0, step=0.1)

        i_med = m3.number_input("Corrente observada (mA)", min_value=0.0, step=1.0)



        observacoes = st.text_area("Observações da atividade")

        foto_evidencia = st.file_uploader(

            "Foto obrigatória da bancada/multímetro (evidência) *",

            type=["png", "jpg", "jpeg"],

        )



        enviado = st.form_submit_button("Salvar Registro Rastreável", type="primary", use_container_width=True)



        if enviado:

            if not (nome_grupo.strip() and turma.strip() and monitor.strip() and escola.strip()):

                st.error("Preencha todos os campos obrigatórios (*).")

            elif foto_evidencia is None:

                st.error("Anexe uma foto da bancada ou do multímetro para validar e rastrear este registro.")

            else:

                agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                hash_foto = gerar_hash_bytes(foto_evidencia.getvalue())

                reg_id = f"OFC-{len(st.session_state['registros_oficina']) + 1:03d}"

                payload = f"{reg_id}|{agora}|{monitor}|{nome_grupo}|{turbina_testada}|{v_med}|{i_med}|{hash_foto}"

                assinatura = gerar_assinatura_registro(payload)



                reg_oficina = {

                    "ID Registro": reg_id,

                    "Data/Hora": agora,

                    "Monitor": monitor.strip(),

                    "Grupo/Aluno": nome_grupo.strip(),

                    "Turma": turma.strip(),

                    "Escola": escola.strip(),

                    "Turbina": turbina_testada,

                    "LED": led_estado,

                    "Tensão (V)": v_med,

                    "Corrente (mA)": i_med,

                    "Potência (mW)": round(v_med * i_med, 2),

                    "Observações": observacoes.strip(),

                    "Hash Evidência": hash_foto,

                    "Assinatura SHA-256": assinatura,

                }

                st.session_state["registros_oficina"].append(reg_oficina)



                salvo_nuvem = salvar_linha_gsheets(

                    spreadsheet,

                    "Oficinas_Registros",

                    list(reg_oficina.keys()),

                    list(reg_oficina.values()),

                )

                if salvo_nuvem:

                    st.success(f"Registro **{reg_id}** salvo na sessão e no Google Sheets! Assinatura: `{assinatura}`")

                else:

                    st.success(f"Registro **{reg_id}** salvo na sessão local com assinatura `{assinatura}`!")



    if st.session_state["registros_oficina"]:

        st.markdown("---")

        st.markdown("#### Registros Validados nesta Sessão")

        df_reg = pd.DataFrame(st.session_state["registros_oficina"])

        st.dataframe(df_reg, use_container_width=True)



        csv_oficina = df_reg.to_csv(index=False).encode("utf-8")

        st.download_button(

            label="Baixar registros rastreáveis (.csv)",

            data=csv_oficina,

            file_name="registros_oficina_rastreaveis_ufcirj.csv",

            mime="text/csv",

            type="primary",

        )
