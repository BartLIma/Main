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

                dt_ini = converter_data(inicio_str)
                dt_fim = converter_data(fim_str)
                dt_lim = converter_data(limite_pc_str)
                dt_env = converter_data(envio_pc_str)
                hoje = datetime.now()

                st.markdown("---")
                if dt_ini and dt_fim and dt_fim > dt_ini:
                    total_dias_vig = (dt_fim - dt_ini).days
                    dias_passados = (hoje - dt_ini).days
                    perc_vig = max(0.0, min(1.0, dias_passados / total_dias_vig))
                    dias_restantes_vig = (dt_fim - hoje).days

                    st.write(f"**Linha do Tempo da Vigência:** {perc_vig * 100:.1f}% decorrida")
                    st.progress(perc_vig)

                    if dt_env:
                        if dt_env < dt_fim:
                            st.success(f"✅ **Apresentação Antecipada:** A PC foi enviada {(dt_fim - dt_env).days} dias antes do término da vigência!")
                        else:
                            st.info(f"📩 **PC Enviada:** Apresentada em {envio_pc_str}.")
                    elif dias_restantes_vig >= 0:
                        st.info(f"⏳ **Em Vigência:** Restam **{dias_restantes_vig} dias** para o término da execução.")
                    else:
                        st.warning("⚠️ **Vigência Encerrada:** Convênio em fase de Prestação de Contas (prazo de 60 dias).")
                        if dt_lim and dt_lim > dt_fim:
                            total_prazo_pc = (dt_lim - dt_fim).days
                            dias_apos_fim = (hoje - dt_fim).days
                            perc_pc_prazo = max(0.0, min(1.0, dias_apos_fim / total_prazo_pc))
                            dias_restantes_pc = (dt_lim - hoje).days

                            st.write(f"**Decurso do Prazo para Entrega da PC (60 dias):** {perc_pc_prazo * 100:.1f}%")
                            st.progress(perc_pc_prazo)
                            if dias_restantes_pc >= 0:
                                st.warning(f"⏰ Restam **{dias_restantes_pc} dias** para a data limite de entrega da PC ({limite_pc_str}).")
                            else:
                                st.error(f"🚨 **Prazo Expirado:** Atraso de **{abs(dias_restantes_pc)} dias** na entrega da PC!")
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

                # Comparativo inteligente: Execução vs. Tempo de Vigência (apenas se estiver em execução)
                if "execu" in situacao_exec.lower():
                    dt_ini = converter_data(obter_valor(resultado, 'Inicio Vigencia'))
                    dt_fim = converter_data(obter_valor(resultado, 'Fim Vigencia'))
                    if dt_ini and dt_fim and dt_fim > dt_ini:
                        perc_tempo = max(0.0, min(1.0, (datetime.now() - dt_ini).days / (dt_fim - dt_ini).days))
                        if perc_tempo - perc_exec > 0.25:
                            st.warning(f"⚠️ **Atenção ao Ritmo:** Já decorreram **{perc_tempo*100:.0f}%** da vigência, mas a execução está em **{perc_exec*100:.0f}%**.")
                        else:
                            st.success(f"✅ **Ritmo Adequado:** Execução ({perc_exec*100:.0f}%) compatível com o tempo decorrido ({perc_tempo*100:.0f}%).")
                    analise_pc_str = obter_valor(resultado, 'Percentual de Evolucao da Analise PC')
                    dias_apos_envio_str = obter_valor(resultado, 'Dias apos Envio da PC')
                    perc_analise = converter_percentual(analise_pc_str)

                    st.write(f"**Percentual de Evolução da Análise PC:** {analise_pc_str}")
                    st.progress(perc_analise)

                    # Alerta de eficiência da análise com base nos dias após o envio
                    try:
                        dias_espera = float(str(dias_apos_envio_str).replace(",", "."))
                        if dias_espera > 90 and perc_analise < 0.50:
                            st.error(f"🐢 **Alerta de Eficiência:** PC enviada há **{int(dias_espera)} dias** com apenas **{perc_analise*100:.0f}%** da análise concluída.")
                        elif dias_espera > 0:
                            st.info(f"⏱️ Tempo decorrido desde o envio da PC: **{int(dias_espera)} dias**.")
                    except Exception:
                        pass
