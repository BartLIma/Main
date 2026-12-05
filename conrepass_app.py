import pandas as pd
import streamlit as st
import unicodedata
from datetime import datetime
from io import BytesIO

# Senha fixa
senha_correta = "ditre123"

if "acesso_liberado" not in st.session_state:
    st.session_state["acesso_liberado"] = False

# --- TELA DE LOGIN SEGURA ---
if not st.session_state["acesso_liberado"]:
    st.title("🔐 Guardiã dos Dados - Autenticação")
    col_login, _ = st.columns(2)
    with col_login:
        senha = st.text_input("Digite a senha para acessar:", type="password")
        if st.button("Entrar", use_container_width=True):
            if senha == senha_correta:
                st.session_state["acesso_liberado"] = True
                st.rerun()
            else:
                st.error("Senha incorreta! Tente novamente.")

# --- APLICATIVO PRINCIPAL LIBERADO ---
if st.session_state["acesso_liberado"]:

    def normalizar_texto(texto):
        t = str(texto).strip().lower()
        t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
        return " ".join(t.split())

    def tratar_formato_cientifico(valor, eh_cnpj=False):
        s = str(valor).strip()
        if not s or s.lower() == "nan":
            return ""
        if s.endswith('.0'):
            s = s[:-2]
        s_checagem = s.replace(",", ".").lower()
        if 'e+' in s_checagem:
            try:
                s = f"{float(s_checagem):.0f}"
            except Exception:
                pass
        if eh_cnpj:
            s_limpo = s.replace(".", "").replace(",", "").replace("-", "").replace("/", "").strip()
            s = s_limpo.zfill(14) if (s_limpo.isdigit() and len(s_limpo) < 14) else s_limpo
        return s

    def tratar_sei(x):
        return tratar_formato_cientifico(x, eh_cnpj=False)

    def tratar_cnpj(x):
        return tratar_formato_cientifico(x, eh_cnpj=True)

    def converter_percentual(valor):
        if valor is None or str(valor).strip() in ["", "Não informado", "nan", "None"]:
            return 0.0
        s = str(valor).replace("%", "").replace(",", ".").strip()
        try:
            num = float(s)
            if num > 1.0:
                num = num / 100.0
            return max(0.0, min(1.0, num))
        except Exception:
            return 0.0
    def converter_moeda(valor):
        """Converte valores monetários (ex: '150.000,50' ou '150000.50') em float."""
        if valor is None or str(valor).strip() in ["", "Não informado", "nan", "None"]:
            return 0.0
        s = str(valor).replace("R$", "").strip()
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        try:
            return float(s)
        except Exception:
            return 0.0

    def converter_data(valor):
        s = str(valor).strip()
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(s[:10], fmt)
            except Exception:
                continue
        return None
    def barra_progresso_colorida(percentual_0_a_100, cor_hex, texto_interno=""):
        largura = max(0.0, min(100.0, float(percentual_0_a_100)))
        html = f"""
        <div style="width: 100%; background-color: #e9ecef; border-radius: 8px; height: 22px; overflow: hidden; margin-bottom: 10px;">
            <div style="width: {largura}%; background-color: {cor_hex}; height: 100%; text-align: center; color: white; font-weight: bold; font-size: 12px; line-height: 22px; transition: width 0.4s ease;">
                {texto_interno}
            </div>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)

    # CARREGAMENTO TRI-SEGURO ATUALIZADO
    try:
        df = pd.read_csv(
            "convenios.csv",
            sep=",",
            encoding="utf-8-sig",
            dtype={"Instrumento": str},
            converters={
                "Ano": lambda x: str(x).replace(".0", "").strip(),
                "CNPJ": tratar_cnpj,
                "Processo SEI": tratar_sei
            }
        )
    except Exception:
        df = pd.read_csv(
            "convenios.csv",
            sep=";",
            encoding="utf-8-sig",
            dtype={"Instrumento": str},
            converters={
                "Ano": lambda x: str(x).replace(".0", "").strip(),
                "CNPJ": tratar_cnpj,
                "Processo SEI": tratar_sei
            }
        )

    df.columns = df.columns.str.strip()
    mapa_colunas = {normalizar_texto(col): col for col in df.columns}
    # Remove linhas com erro de fórmula do Excel (#REF!, #N/D, etc.) ou vazias na coluna Instrumento
    df = df[df["Instrumento"].notna()]
    df = df[~df["Instrumento"].astype(str).str.strip().str.startswith("#")]
    df = df[df["Instrumento"].astype(str).str.strip() != ""]
  

    def obter_valor(linha_df, nome_coluna, padrao="Não informado"):
        chave = normalizar_texto(nome_coluna)
        col_real = mapa_colunas.get(chave)
        if col_real and col_real in linha_df.columns:
            val = linha_df[col_real].values[0]
            if pd.isna(val) or str(val).strip() == "" or str(val).strip().lower() == "nan":
                return padrao
            return val
        return f"[Coluna '{nome_coluna}' não encontrada]"

    st.title("🔍 Consulta de Convênios (Conrepass)")

    col_sel, _ = st.columns(2)
    with col_sel:
        instrumentos = sorted(df["Instrumento"].dropna().unique())
        instrumento = st.selectbox("Selecione o número do convênio:", instrumentos)

    if instrumento:
        resultado = df[df["Instrumento"].astype(str).str.strip() == str(instrumento).strip()]

        if not resultado.empty:
            st.sidebar.header("Menu de Controle")
            menu_blocos = st.sidebar.radio(
                "Selecione o Bloco de Informações",
                [
                    "🔑 Identificação",
                    "📅 Vigência / Datas",
                    "📊 Execução Financeira",
                    "📑 Prestação de Contas",
                    "📝 Monitoramento",
                    "⚠️ Alertas",
                    "🗒️ Anotações e OBS"
                ]
            )

            st.sidebar.markdown("---")
            st.sidebar.subheader("Ações do Repass")

            csv_data = df.to_csv(sep=";", index=False, encoding="utf-8-sig").encode("utf-8-sig")
            st.sidebar.download_button(
                label="📥 Baixar Base Completa",
                data=csv_data,
                file_name="convenios_atualizado.csv",
                mime="text/csv",
                use_container_width=True
            )

            st.markdown("---")
            st.subheader(f"📌 {menu_blocos} — Convênio nº {instrumento}")

            if "🔑 Identificação" in menu_blocos:
                col_a, col_b = st.columns(2)
                with col_a:
                    st.write(f"**Instrumento:** {obter_valor(resultado, 'Instrumento')}")
                    st.write(f"**Ano:** {obter_valor(resultado, 'Ano')}")
                    st.write(f"**Modalidade:** {obter_valor(resultado, 'Modalidade')}")
                    st.write(f"**Processo SEI:** {obter_valor(resultado, 'Processo SEI')}")
                with col_b:
                    st.write(f"**Nome Proponente:** {obter_valor(resultado, 'Nome Proponente')}")
                    st.write(f"**CNPJ:** {obter_valor(resultado, 'CNPJ')}")
                    st.write(f"**Situação:** {obter_valor(resultado, 'Situacao')}")
                st.info(f"**Objeto:** {obter_valor(resultado, 'Objeto')}")
                
            elif "📅 Vigência / Datas" in menu_blocos:
                inicio_str = obter_valor(resultado, 'Inicio Vigencia')
                fim_str = obter_valor(resultado, 'Fim Vigencia')
                limite_pc_str = obter_valor(resultado, 'Data Limite para Apresentar PC')
                envio_pc_str = obter_valor(resultado, 'Data de Envio da PC')

                col_v1, col_v2 = st.columns(2)
                with col_v1:
                    st.write(f"**Início Vigência:** {inicio_str}")
                    st.write(f"**Fim Vigência:** {fim_str}")
                with col_v2:
                    st.write(f"**Data Limite para Apresentar PC:** {limite_pc_str}")
                    st.write(f"**Prestação de Contas Apresentada em:** {envio_pc_str}")

                # Definição das datas convertidas (precisa vir antes do 'if')
                dt_ini = converter_data(inicio_str)
                dt_fim = converter_data(fim_str)
                dt_lim = converter_data(limite_pc_str)
                dt_env = converter_data(envio_pc_str)
                hoje = datetime.now()

                st.markdown("---")
                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_restantes_vig = (dt_fim - hoje).days

                    if dias_restantes_vig <= 0:
                        # Prazo esgotado -> Barra 100% vermelha
                        st.write("**Status da Vigência:** Prazo esgotado (0% restante)")
                        barra_progresso_colorida(100, "#dc3545", "VIGÊNCIA ESGOTADA")
                    else:
                        perc_restante = max(0.0, min(100.0, (dias_restantes_vig / total_dias_vig) * 100))
                        # Verde se ainda tem mais de 25% do prazo; Azul se está no quarto final
                        cor_barra = "#28a745" if perc_restante > 25 else "#007bff"
                        st.write(f"**Prazo Restante da Vigência:** {perc_restante:.1f}% ({dias_restantes_vig} dias restantes)")
                        barra_progresso_colorida(perc_restante, cor_barra, f"{perc_restante:.1f}% restante")

                    if dt_env:
                        if dt_env < dt_fim:
                            st.success(f"✅ **Apresentação Antecipada:** A PC foi enviada {(dt_fim - dt_env).days} dias antes do término da vigência!")
                        else:
                            st.info(f"📩 **PC Enviada:** Apresentada em {envio_pc_str}.")
                    elif dias_restantes_vig > 0:
                        st.info(f"⏳ **Em Vigência:** Restam **{dias_restantes_vig} dias** para o término da execução.")
                    else:
                        st.warning("⚠️ **Vigência Encerrada:** Convênio em fase de Prestação de Contas (prazo de 60 dias).")
                        if dt_lim and dt_lim > dt_fim:
                            total_prazo_pc = (dt_lim - dt_fim).days
                            dias_restantes_pc = (dt_lim - hoje).days

                            if dias_restantes_pc <= 0:
                                st.write("**Prazo para Entrega da PC (60 dias):** Esgotado")
                                barra_progresso_colorida(100, "#dc3545", "PRAZO DE PC EXPIRADO")
                                st.error(f"🚨 **Prazo Expirado:** Atraso de **{abs(dias_restantes_pc)} dias** na entrega da PC!")
                            else:
                                perc_pc_restante = max(0.0, min(100.0, (dias_restantes_pc / total_prazo_pc) * 100))
                                cor_pc = "#28a745" if perc_pc_restante > 25 else "#007bff"
                                st.write(f"**Prazo Restante para Entrega da PC:** {perc_pc_restante:.1f}% ({dias_restantes_pc} dias restantes)")
                                barra_progresso_colorida(perc_pc_restante, cor_pc, f"{perc_pc_restante:.1f}% restante")
                                st.warning(f"⏰ Restam **{dias_restantes_pc} dias** para a data limite de entrega da PC ({limite_pc_str}).")

           
# --- FIM DO BLOCO 1 ---
                        elif "📊 Execução Financeira" in menu_blocos:
                val_global_str = obter_valor(resultado, 'Valor Global')
                val_empenhado_str = obter_valor(resultado, 'Valor Empenhado')
                val_liberado_str = obter_valor(resultado, 'Valor Liberado')
                val_contra_str = obter_valor(resultado, 'Valor de Contrapartida')
                ingresso_str = obter_valor(resultado, 'Ingresso de $')
                movimentacoes_str = obter_valor(resultado, 'Total em Movimentacoes Financeiras')
                saldo_str = obter_valor(resultado, 'Saldo em conta')
                devolvido_str = obter_valor(resultado, 'Vl Devolvido')
                exec_fin_cc_str = obter_valor(resultado, 'Execucao Financeira Concedente e Convenente')
                dev_uniao_str = obter_valor(resultado, 'Devolucao de Saldo p Uniao')
                resto_pagar_str = obter_valor(resultado, 'Resto a Pagar')

                col_c, col_d = st.columns(2)
                with col_c:
                    st.write(f"**Valor Global:** R$ {val_global_str}")
                    st.write(f"**Valor Empenhado:** R$ {val_empenhado_str}")
                    st.write(f"**Valor Liberado:** R$ {val_liberado_str}")
                    st.write(f"**Valor de Contrapartida:** R$ {val_contra_str}")
                    st.write(f"**Ingresso de R$ (Rendimentos/Contrapartida):** {ingresso_str}")
                with col_d:
                    st.write(f"**Total em Movimentações:** R$ {movimentacoes_str}")
                    st.write(f"**Saldo em Conta:** R$ {saldo_str}")
                    st.write(f"**Vl Devolvido:** R$ {devolvido_str}")
                    st.write(f"**Execução Financeira Conc./Conv.:** R$ {exec_fin_cc_str}")
                    st.write(f"**Devolução de Saldo p/ União:** R$ {dev_uniao_str}")
                st.warning(f"**Resto a Pagar:** R$ {resto_pagar_str}")

                # --- INDICADORES COMPARATIVOS FÍSICO-FINANCEIROS E DE VIGÊNCIA ---
                st.markdown("---")
                st.markdown("#### 📈 Indicadores Físico-Financeiros & Risco de Prazo")

                val_liberado = converter_moeda(val_liberado_str)
                val_executado = converter_moeda(exec_fin_cc_str)
                exec_fisica_str = obter_valor(resultado, 'Execução Física')
                perc_fisica_100 = converter_percentual(exec_fisica_str) * 100

                # Percentual da execução financeira sobre o valor liberado
                if val_liberado > 0:
                    perc_fin_liberado = (val_executado / val_liberado) * 100
                else:
                    perc_fin_liberado = 0.0

                col_ind1, col_ind2 = st.columns(2)
                with col_ind1:
                    st.write(f"**Execução Financeira (sobre Liberado):** {perc_fin_liberado:.1f}%")
                    cor_fin = "#28a745" if perc_fin_liberado >= 100 else ("#007bff" if perc_fin_liberado >= 50 else "#ffc107")
                    barra_progresso_colorida(min(100.0, perc_fin_liberado), cor_fin, f"{perc_fin_liberado:.1f}% do liberado")

                with col_ind2:
                    st.write(f"**Execução Física do Objeto:** {perc_fisica_100:.1f}%")
                    cor_fis = "#28a745" if perc_fisica_100 >= 100 else ("#007bff" if perc_fisica_100 >= 50 else "#ffc107")
                    barra_progresso_colorida(perc_fisica_100, cor_fis, f"{perc_fisica_100:.1f}% físico")

                # Verificação de prazo restante da vigência
                dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                hoje = datetime.now()

                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_restantes = (dt_fim - hoje).days
                    perc_tempo_restante = max(0.0, (dias_restantes / total_dias_vig) * 100)

                    # Crítica 1: Execução financeira < 100% do liberado E física < 100% com prazo crítico
                    if perc_fin_liberado < 100.0 and perc_fisica_100 < 100.0:
                        if dias_restantes <= 0:
                            st.error(
                                f"🚨 **CRÍTICA DE ENCERRAMENTO:** Vigência **esgotada** com execução financeira em "
                                f"**{perc_fin_liberado:.1f}%** do liberado e execução física em **{perc_fisica_100:.1f}%**. "
                                f"Risco imediato de devolução de saldo ou inexecução parcial!"
                            )
                        elif dias_restantes <= 60 or perc_tempo_restante <= 20.0:
                            st.warning(
                                f"⚠️ **ALERTA CRÍTICO DE PRAZO:** Restam apenas **{dias_restantes} dias** ({perc_tempo_restante:.1f}% da vigência), "
                                f"mas a execução financeira está em **{perc_fin_liberado:.1f}%** do liberado e a física em **{perc_fisica_100:.1f}%**."
                            )

                    # Crítica 2 (Bônus): Descompasso físico-financeiro (financeiro muito à frente do físico)
                    if perc_fin_liberado - perc_fisica_100 > 20.0:
                        st.info(
                            f"🔎 **Nota Técnica (Descompasso):** A execução financeira ({perc_fin_liberado:.1f}%) está "
                            f"**{perc_fin_liberado - perc_fisica_100:.1f} pontos percentuais** acima da execução física ({perc_fisica_100:.1f}%)."
                        )
            elif "📊 Execução Financeira" in menu_blocos:
                val_global_str = obter_valor(resultado, 'Valor Global')
                val_empenhado_str = obter_valor(resultado, 'Valor Empenhado')
                val_liberado_str = obter_valor(resultado, 'Valor Liberado')
                val_contra_str = obter_valor(resultado, 'Valor de Contrapartida')
                ingresso_str = obter_valor(resultado, 'Ingresso de $')
                movimentacoes_str = obter_valor(resultado, 'Total em Movimentacoes Financeiras')
                saldo_str = obter_valor(resultado, 'Saldo em conta')
                devolvido_str = obter_valor(resultado, 'Vl Devolvido')
                exec_fin_cc_str = obter_valor(resultado, 'Execucao Financeira Concedente e Convenente')
                dev_uniao_str = obter_valor(resultado, 'Devolucao de Saldo p Uniao')
                resto_pagar_str = obter_valor(resultado, 'Resto a Pagar')

                col_c, col_d = st.columns(2)
                with col_c:
                    st.write(f"**Valor Global:** R$ {val_global_str}")
                    st.write(f"**Valor Empenhado:** R$ {val_empenhado_str}")
                    st.write(f"**Valor Liberado:** R$ {val_liberado_str}")
                    st.write(f"**Valor de Contrapartida:** R$ {val_contra_str}")
                    st.write(f"**Ingresso de R$ (Rendimentos/Contrapartida):** {ingresso_str}")
                with col_d:
                    st.write(f"**Total em Movimentações:** R$ {movimentacoes_str}")
                    st.write(f"**Saldo em Conta:** R$ {saldo_str}")
                    st.write(f"**Vl Devolvido:** R$ {devolvido_str}")
                    st.write(f"**Execução Financeira Conc./Conv.:** R$ {exec_fin_cc_str}")
                    st.write(f"**Devolução de Saldo p/ União:** R$ {dev_uniao_str}")
                st.warning(f"**Resto a Pagar:** R$ {resto_pagar_str}")

                # --- INDICADORES COMPARATIVOS FÍSICO-FINANCEIROS E DE VIGÊNCIA ---
                st.markdown("---")
                st.markdown("#### 📈 Indicadores Físico-Financeiros & Risco de Prazo")

                val_liberado = converter_moeda(val_liberado_str)
                val_executado = converter_moeda(exec_fin_cc_str)
                exec_fisica_str = obter_valor(resultado, 'Execução Física')
                perc_fisica_100 = converter_percentual(exec_fisica_str) * 100

                # Percentual da execução financeira sobre o valor liberado
                if val_liberado > 0:
                    perc_fin_liberado = (val_executado / val_liberado) * 100
                else:
                    perc_fin_liberado = 0.0

                col_ind1, col_ind2 = st.columns(2)
                with col_ind1:
                    st.write(f"**Execução Financeira (sobre Liberado):** {perc_fin_liberado:.1f}%")
                    cor_fin = "#28a745" if perc_fin_liberado >= 100 else ("#007bff" if perc_fin_liberado >= 50 else "#ffc107")
                    barra_progresso_colorida(min(100.0, perc_fin_liberado), cor_fin, f"{perc_fin_liberado:.1f}% do liberado")

                with col_ind2:
                    st.write(f"**Execução Física do Objeto:** {perc_fisica_100:.1f}%")
                    cor_fis = "#28a745" if perc_fisica_100 >= 100 else ("#007bff" if perc_fisica_100 >= 50 else "#ffc107")
                    barra_progresso_colorida(perc_fisica_100, cor_fis, f"{perc_fisica_100:.1f}% físico")

                # Verificação de prazo restante da vigência
                dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                hoje = datetime.now()

                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_restantes = (dt_fim - hoje).days
                    perc_tempo_restante = max(0.0, (dias_restantes / total_dias_vig) * 100)

                    # Crítica 1: Execução financeira < 100% do liberado E física < 100% com prazo crítico
                    if perc_fin_liberado < 100.0 and perc_fisica_100 < 100.0:
                        if dias_restantes <= 0:
                            st.error(
                                f"🚨 **CRÍTICA DE ENCERRAMENTO:** Vigência **esgotada** com execução financeira em "
                                f"**{perc_fin_liberado:.1f}%** do liberado e execução física em **{perc_fisica_100:.1f}%**. "
                                f"Risco imediato de devolução de saldo ou inexecução parcial!"
                            )
                        elif dias_restantes <= 60 or perc_tempo_restante <= 20.0:
                            st.warning(
                                f"⚠️ **ALERTA CRÍTICO DE PRAZO:** Restam apenas **{dias_restantes} dias** ({perc_tempo_restante:.1f}% da vigência), "
                                f"mas a execução financeira está em **{perc_fin_liberado:.1f}%** do liberado e a física em **{perc_fisica_100:.1f}%**."
                            )

                    # Crítica 2 (Bônus): Descompasso físico-financeiro (financeiro muito à frente do físico)
                    if perc_fin_liberado - perc_fisica_100 > 20.0:
                        st.info(
                            f"🔎 **Nota Técnica (Descompasso):** A execução financeira ({perc_fin_liberado:.1f}%) está "
                            f"**{perc_fin_liberado - perc_fisica_100:.1f} pontos percentuais** acima da execução física ({perc_fisica_100:.1f}%)."
                        )
            elif "📊 Execução Financeira" in menu_blocos:
                val_global_str = obter_valor(resultado, 'Valor Global')
                val_empenhado_str = obter_valor(resultado, 'Valor Empenhado')
                val_liberado_str = obter_valor(resultado, 'Valor Liberado')
                val_contra_str = obter_valor(resultado, 'Valor de Contrapartida')
                ingresso_str = obter_valor(resultado, 'Ingresso de $')
                movimentacoes_str = obter_valor(resultado, 'Total em Movimentacoes Financeiras')
                saldo_str = obter_valor(resultado, 'Saldo em conta')
                devolvido_str = obter_valor(resultado, 'Vl Devolvido')
                exec_fin_cc_str = obter_valor(resultado, 'Execucao Financeira Concedente e Convenente')
                dev_uniao_str = obter_valor(resultado, 'Devolucao de Saldo p Uniao')
                resto_pagar_str = obter_valor(resultado, 'Resto a Pagar')

                col_c, col_d = st.columns(2)
                with col_c:
                    st.write(f"**Valor Global:** R$ {val_global_str}")
                    st.write(f"**Valor Empenhado:** R$ {val_empenhado_str}")
                    st.write(f"**Valor Liberado:** R$ {val_liberado_str}")
                    st.write(f"**Valor de Contrapartida:** R$ {val_contra_str}")
                    st.write(f"**Ingresso de R$ (Rendimentos/Contrapartida):** {ingresso_str}")
                with col_d:
                    st.write(f"**Total em Movimentações:** R$ {movimentacoes_str}")
                    st.write(f"**Saldo em Conta:** R$ {saldo_str}")
                    st.write(f"**Vl Devolvido:** R$ {devolvido_str}")
                    st.write(f"**Execução Financeira Conc./Conv.:** R$ {exec_fin_cc_str}")
                    st.write(f"**Devolução de Saldo p/ União:** R$ {dev_uniao_str}")
                st.warning(f"**Resto a Pagar:** R$ {resto_pagar_str}")

                # --- INDICADORES COMPARATIVOS FÍSICO-FINANCEIROS E DE VIGÊNCIA ---
                st.markdown("---")
                st.markdown("#### 📈 Indicadores Físico-Financeiros & Risco de Prazo")

                val_liberado = converter_moeda(val_liberado_str)
                val_executado = converter_moeda(exec_fin_cc_str)
                exec_fisica_str = obter_valor(resultado, 'Execução Física')
                perc_fisica_100 = converter_percentual(exec_fisica_str) * 100

                # Percentual da execução financeira sobre o valor liberado
                if val_liberado > 0:
                    perc_fin_liberado = (val_executado / val_liberado) * 100
                else:
                    perc_fin_liberado = 0.0

                col_ind1, col_ind2 = st.columns(2)
                with col_ind1:
                    st.write(f"**Execução Financeira (sobre Liberado):** {perc_fin_liberado:.1f}%")
                    cor_fin = "#28a745" if perc_fin_liberado >= 100 else ("#007bff" if perc_fin_liberado >= 50 else "#ffc107")
                    barra_progresso_colorida(min(100.0, perc_fin_liberado), cor_fin, f"{perc_fin_liberado:.1f}% do liberado")

                with col_ind2:
                    st.write(f"**Execução Física do Objeto:** {perc_fisica_100:.1f}%")
                    cor_fis = "#28a745" if perc_fisica_100 >= 100 else ("#007bff" if perc_fisica_100 >= 50 else "#ffc107")
                    barra_progresso_colorida(perc_fisica_100, cor_fis, f"{perc_fisica_100:.1f}% físico")

                # Verificação de prazo restante da vigência
                dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                hoje = datetime.now()

                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_restantes = (dt_fim - hoje).days
                    perc_tempo_restante = max(0.0, (dias_restantes / total_dias_vig) * 100)

                    # Crítica 1: Execução financeira < 100% do liberado E física < 100% com prazo crítico
                    if perc_fin_liberado < 100.0 and perc_fisica_100 < 100.0:
                        if dias_restantes <= 0:
                            st.error(
                                f"🚨 **CRÍTICA DE ENCERRAMENTO:** Vigência **esgotada** com execução financeira em "
                                f"**{perc_fin_liberado:.1f}%** do liberado e execução física em **{perc_fisica_100:.1f}%**. "
                                f"Risco imediato de devolução de saldo ou inexecução parcial!"
                            )
                        elif dias_restantes <= 60 or perc_tempo_restante <= 20.0:
                            st.warning(
                                f"⚠️ **ALERTA CRÍTICO DE PRAZO:** Restam apenas **{dias_restantes} dias** ({perc_tempo_restante:.1f}% da vigência), "
                                f"mas a execução financeira está em **{perc_fin_liberado:.1f}%** do liberado e a física em **{perc_fisica_100:.1f}%**."
                            )

                    # Crítica 2 (Bônus): Descompasso físico-financeiro (financeiro muito à frente do físico)
                    if perc_fin_liberado - perc_fisica_100 > 20.0:
                        st.info(
                            f"🔎 **Nota Técnica (Descompasso):** A execução financeira ({perc_fin_liberado:.1f}%) está "
                            f"**{perc_fin_liberado - perc_fisica_100:.1f} pontos percentuais** acima da execução física ({perc_fisica_100:.1f}%)."
                        )
            elif "📊 Execução Financeira" in menu_blocos:
                val_global_str = obter_valor(resultado, 'Valor Global')
                val_empenhado_str = obter_valor(resultado, 'Valor Empenhado')
                val_liberado_str = obter_valor(resultado, 'Valor Liberado')
                val_contra_str = obter_valor(resultado, 'Valor de Contrapartida')
                ingresso_str = obter_valor(resultado, 'Ingresso de $')
                movimentacoes_str = obter_valor(resultado, 'Total em Movimentacoes Financeiras')
                saldo_str = obter_valor(resultado, 'Saldo em conta')
                devolvido_str = obter_valor(resultado, 'Vl Devolvido')
                exec_fin_cc_str = obter_valor(resultado, 'Execucao Financeira Concedente e Convenente')
                dev_uniao_str = obter_valor(resultado, 'Devolucao de Saldo p Uniao')
                resto_pagar_str = obter_valor(resultado, 'Resto a Pagar')

                col_c, col_d = st.columns(2)
                with col_c:
                    st.write(f"**Valor Global:** R$ {val_global_str}")
                    st.write(f"**Valor Empenhado:** R$ {val_empenhado_str}")
                    st.write(f"**Valor Liberado:** R$ {val_liberado_str}")
                    st.write(f"**Valor de Contrapartida:** R$ {val_contra_str}")
                    st.write(f"**Ingresso de R$ (Rendimentos/Contrapartida):** {ingresso_str}")
                with col_d:
                    st.write(f"**Total em Movimentações:** R$ {movimentacoes_str}")
                    st.write(f"**Saldo em Conta:** R$ {saldo_str}")
                    st.write(f"**Vl Devolvido:** R$ {devolvido_str}")
                    st.write(f"**Execução Financeira Conc./Conv.:** R$ {exec_fin_cc_str}")
                    st.write(f"**Devolução de Saldo p/ União:** R$ {dev_uniao_str}")
                st.warning(f"**Resto a Pagar:** R$ {resto_pagar_str}")

                # --- INDICADORES COMPARATIVOS FÍSICO-FINANCEIROS E DE VIGÊNCIA ---
                st.markdown("---")
                st.markdown("#### 📈 Indicadores Físico-Financeiros & Risco de Prazo")

                val_liberado = converter_moeda(val_liberado_str)
                val_executado = converter_moeda(exec_fin_cc_str)
                exec_fisica_str = obter_valor(resultado, 'Execução Física')
                perc_fisica_100 = converter_percentual(exec_fisica_str) * 100

                # Percentual da execução financeira sobre o valor liberado
                if val_liberado > 0:
                    perc_fin_liberado = (val_executado / val_liberado) * 100
                else:
                    perc_fin_liberado = 0.0

                col_ind1, col_ind2 = st.columns(2)
                with col_ind1:
                    st.write(f"**Execução Financeira (sobre Liberado):** {perc_fin_liberado:.1f}%")
                    cor_fin = "#28a745" if perc_fin_liberado >= 100 else ("#007bff" if perc_fin_liberado >= 50 else "#ffc107")
                    barra_progresso_colorida(min(100.0, perc_fin_liberado), cor_fin, f"{perc_fin_liberado:.1f}% do liberado")

                with col_ind2:
                    st.write(f"**Execução Física do Objeto:** {perc_fisica_100:.1f}%")
                    cor_fis = "#28a745" if perc_fisica_100 >= 100 else ("#007bff" if perc_fisica_100 >= 50 else "#ffc107")
                    barra_progresso_colorida(perc_fisica_100, cor_fis, f"{perc_fisica_100:.1f}% físico")

                # Verificação de prazo restante da vigência
                dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                hoje = datetime.now()

                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_restantes = (dt_fim - hoje).days
                    perc_tempo_restante = max(0.0, (dias_restantes / total_dias_vig) * 100)

                    # Crítica 1: Execução financeira < 100% do liberado E física < 100% com prazo crítico
                    if perc_fin_liberado < 100.0 and perc_fisica_100 < 100.0:
                        if dias_restantes <= 0:
                            st.error(
                                f"🚨 **CRÍTICA DE ENCERRAMENTO:** Vigência **esgotada** com execução financeira em "
                                f"**{perc_fin_liberado:.1f}%** do liberado e execução física em **{perc_fisica_100:.1f}%**. "
                                f"Risco imediato de devolução de saldo ou inexecução parcial!"
                            )
                        elif dias_restantes <= 60 or perc_tempo_restante <= 20.0:
                            st.warning(
                                f"⚠️ **ALERTA CRÍTICO DE PRAZO:** Restam apenas **{dias_restantes} dias** ({perc_tempo_restante:.1f}% da vigência), "
                                f"mas a execução financeira está em **{perc_fin_liberado:.1f}%** do liberado e a física em **{perc_fisica_100:.1f}%**."
                            )

                    # Crítica 2 (Bônus): Descompasso físico-financeiro (financeiro muito à frente do físico)
                    if perc_fin_liberado - perc_fisica_100 > 20.0:
                        st.info(
                            f"🔎 **Nota Técnica (Descompasso):** A execução financeira ({perc_fin_liberado:.1f}%) está "
                            f"**{perc_fin_liberado - perc_fisica_100:.1f} pontos percentuais** acima da execução física ({perc_fisica_100:.1f}%)."
                        )
            elif "📑 Prestação de Contas" in menu_blocos:
                col_e, col_f = st.columns(2)
                with col_e:
                    st.write(f"**Dias de Atraso Envio da PC:** {obter_valor(resultado, 'Dias de Atraso Envio da PC')}")
                    st.write(f"**PC Informatizada:** {obter_valor(resultado, 'PC Informatizada')}")
                    st.write(f"**Nota de Risco:** {obter_valor(resultado, 'Nota de Risco')}")
                    st.write(f"**Limite Toler Risco:** {obter_valor(resultado, 'Limite Toler Risco')}")
                    st.write(f"**Faixa de Risco:** {obter_valor(resultado, 'Faixa de Risco')}")
                    st.write(f"**Grau de Prioridade:** {obter_valor(resultado, 'Grau de Prioridade')}")
                with col_f:
                    st.write(f"**Relatórios de Execução:** {obter_valor(resultado, 'Relatorios de Execucao')}")
                    st.write(f"**Parecer Financeiro:** {obter_valor(resultado, 'Parecer Financeiro')}")
                    st.write(f"**Parecer Tec-Mérito:** {obter_valor(resultado, 'Parecer Tec -Merito')}")
                    st.write(f"**Análise de Equipamentos:** {obter_valor(resultado, 'Analise de Equipamentos')}")
                    st.write(f"**Ação de Análise de PC:** {obter_valor(resultado, 'Acao de Analise de PC')}")
                    st.write(f"**Pareceres Incluídos na Plataforma:** {obter_valor(resultado, 'Pareceres Incluidos na Plataforma')}")

                    analise_pc_str = obter_valor(resultado, 'Percentual de Evolucao da Analise PC')
                    dias_apos_envio_str = obter_valor(resultado, 'Dias apos Envio da PC')
                    perc_analise = converter_percentual(analise_pc_str)

                    st.write(f"**Percentual de Evolução da Análise PC:** {analise_pc_str}")
                    st.progress(perc_analise)

                    try:
                        dias_espera = float(str(dias_apos_envio_str).replace(",", "."))
                        if dias_espera > 90 and perc_analise < 0.50:
                            st.error(f"🐢 **Alerta de Eficiência:** PC enviada há **{int(dias_espera)} dias** com apenas **{perc_analise*100:.0f}%** da análise concluída.")
                        elif dias_espera > 0:
                            st.info(f"⏱️ Tempo decorrido desde o envio da PC: **{int(dias_espera)} dias**.")
                    except Exception:
                        pass

            elif "📝 Monitoramento" in menu_blocos:
                situacao_exec = str(obter_valor(resultado, 'Status de Execucao'))
                evol_exec_str = obter_valor(resultado, 'Percental Evolucao da Execucao')
                exec_fisica_str = obter_valor(resultado, 'Execução Física')
                analise_pc_str = obter_valor(resultado, 'Percentual de Evolucao da Analise PC')

                perc_exec = converter_percentual(evol_exec_str)
                perc_fisica = converter_percentual(exec_fisica_str)
                perc_analise = converter_percentual(analise_pc_str)

                col_g, col_h = st.columns(2)
                with col_g:
                    st.write(f"**Situação do Convênio:** {situacao_exec}")
                with col_h:
                    st.write(f"**Técnico / Analista:** {obter_valor(resultado, 'Tecnico / Analista')}")
                    st.write(f"**Data de Vínculo Fiscal:** {obter_valor(resultado, 'Data de Vinculo Fiscal')}")

                st.markdown("---")
                col_p1, col_p2, col_p3 = st.columns(3)
                with col_p1:
                    st.write(f"**Evolução da Execução:** {evol_exec_str}")
                    st.progress(perc_exec)
                with col_p2:
                    st.write(f"**Execução Física:** {exec_fisica_str}")
                    st.progress(perc_fisica)
                with col_p3:
                    st.write(f"**Evolução Análise PC:** {analise_pc_str}")
                    st.progress(perc_analise)

                if "execu" in situacao_exec.lower():
                    dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                    dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                    if dt_ini and dt_fim and dt_fim > dt_ini:
                        perc_tempo = max(0.0, min(1.0, (datetime.now() - dt_ini).days / (dt_fim - dt_ini).days))
                        if perc_tempo - perc_exec > 0.25:
                            st.warning(f"⚠️ **Atenção ao Ritmo:** Já decorreram **{perc_tempo*100:.0f}%** da vigência, mas a execução está em **{perc_exec*100:.0f}%**.")
                        else:
                            st.success(f"✅ **Ritmo Adequado:** Execução ({perc_exec*100:.0f}%) compatível com o tempo decorrido ({perc_tempo*100:.0f}%).")

            elif "⚠️ Alertas" in menu_blocos:
                st.error(f"⚠️ **ALERTA de Execução Financeira:** {obter_valor(resultado, 'ALERTA de Execucao Financeira')}")
                st.error(f"⚠️ **ALERTA Sem Desembolso:** {obter_valor(resultado, 'ALERTA Sem Desembolso')}")
                st.error(f"⚠️ **ALERTA Sem Pgt + 150 Dias:** {obter_valor(resultado, 'ALERTA Sem Pgt + 150 Dias')}")
                st.write(f"**Acórdão TCU1203:** {obter_valor(resultado, 'Acordao TCU1203')}")
                st.write(f"**Grau de Prioridade:** {obter_valor(resultado, 'Grau de Prioridade')}")

            elif "🗒️ Anotações e OBS" in menu_blocos:
                st.text_area(
                    "🗒️ Observações registradas para este convênio:",
                    value=str(obter_valor(resultado, 'ANOTACOES OBS', padrao="")).strip(),
                    height=250,
                    disabled=True
                )

            with st.sidebar.expander("🛠️ Conferir Colunas do CSV"):
                st.write(list(df.columns))

            # --- RODAPÉ DISCRETO PADRONIZADO ---
            st.markdown("---")
            st.markdown(
                "<p style='text-align:right; font-size:12px; color:gray;'>Bartolomeu Lima - Corecon-ES 1541</p>",
                unsafe_allow_html=True
            )
