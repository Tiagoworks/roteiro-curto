---
name: roteiro-curto
description: "Skill Roteiros de Vídeo Curto (Reels, TikTok e Shorts): cria, adapta, decupa e audita roteiros verticais 9:16 com foco em retenção, Triple-Hook (visual, verbal e texto na tela), estruturas narrativas (15s a 3 min), oralidade PT-BR, orçamento WPM, safe zones e CTAs nativos. Acione sempre que pedir roteiro de Reels, TikTok ou Shorts, vídeos dark/faceless (SVG/IA, Blender 3D, motion e recortes de cenas), gancho/hook de 3 segundos, decupagem audiovisual em 3 camadas, loop infinito, matriz de testes para Trial Reels, adaptação de texto longo para vídeo curto ou revisão de retenção e ritmo de fala. Não use para prompts de geradores de vídeo IA (video-prompts), vídeos renderizados por código (video-code), direção de arte estática/identidade (design-grafico) nem roteiros longos horizontais de YouTube ou carrosséis/stories estáticos do Instagram (insta-conteudo)."
---

# Roteiros de Vídeo Curto (Reels, TikTok e Shorts)

Cria, adapta, decupa e audita roteiros verticais 9:16 nativos em PT-BR (Talking-Head ou Dark/Faceless), prontos para gravar, locutar e editar em 3 camadas simultâneas (fala oralizada, texto na tela em safe zone e visual/B-roll com áudio/SFX).

## Mapa de arquivos (carregamento progressivo)

Carregue apenas o arquivo exigido pela etapa atual.

| Arquivo | O que você encontra lá dentro | Quando abrir |
| :--- | :--- | :--- |
| `references/algoritmos-e-metricas-2026.md` | Sinais 2026 de Reels (Mosseri, Sends per Reach, Trial Reels), TikTok (Follower-First, Qualified View 5s, SEO em 3 camadas) e Shorts (Stop+Hold, Stayed to Watch, Engaged Views, 3 min), conformidade/originalidade/IA e matriz de diagnóstico. | Ao calibrar sinais por plataforma, diagnosticar queda no gráfico de retenção, ajustar SEO/legenda ou validar conformidade. |
| `references/engenharia-de-hooks-e-triple-hook.md` | Regras canônicas do frame `0.0s`, Triple-Hook, recompensa nas primeiras 8 palavras (`LEADS/LATE/MISSING`), Hormozi, Kallaway (3-Step e 6 arquétipos) e variações A/B. | Ao construir, corrigir ou variar os primeiros 3 segundos ou quando a abertura estiver fraca. |
| `references/estruturas-narrativas-e-duracao.md` | Regras canônicas de causalidade (*Mas/Por isso*), micro-arco, janela `8s a 15s`, Ending-First, 4-Hat Method, 7 estruturas por funil, 7 formatos (incluindo Dark/Faceless) e 3 modos de escrita. | Ao escolher a espinha narrativa, ordenar blocos causais, aplicar Ending-First ou definir formato. |
| `references/retencao-oralidade-edicao-e-safe-zones.md` | Specs canônicas de retenção, matriz visual Talking-Head e Dark/Faceless (`[CENA CITADA]`, `[SVG/MOTION]`, `[BLENDER 3D]`, `[POP-UP/MSG]`), oralidade PT-BR, WPM (`130/150/170`), sincronia por beat, quebras de padrão (`1.5 a 3s`, teto `4s`), mixagem/ducking (`18 a 26 dB`) e safe zones (`~900x1400 px` orgânico vs. `950x979 px` Meta Ads). | Ao redigir falas PT-BR, calcular orçamento WPM/beat, marcar direção visual ou validar safe zones e áudio. |
| `templates/roteiro-decupado-5-colunas.md` | Tabela executável em 5 colunas (`Tempo \| Fala \| Texto na Tela \| Visual/B-Roll \| Áudio/SFX`), cabeçalho de metadados (Talking-Head ou Dark/Faceless) e pacote SEO. | Ao entregar o roteiro final pronto para gravação e edição. |
| `templates/matriz-de-hooks-e-trial-reels.md` | Molde para 5 a 10 variações de Triple-Hook sobre 1 corpo fixo com hipótese e leitura A/B. | Ao criar baterias de ganchos para teste de retenção ou Trial Reels. |
| `templates/checklist-gate-95-pontos.md` | Rubrica ponderada `0 a 100` (corte obrigatório `>= 95`) antes da gravação. | Na revisão final antes de aprovar qualquer roteiro. |
| `scripts/script_check.py` | Validador Python 3 (stdlib) para PT-BR: palavras, pausas explícitas, sincronia global e por beat (`100 a 240 WPM`), hook `<= 3s`, beats `> 4s`, intervalos invertidos, abertura fraca e clichês de IA (`--target-seconds`, `--json`, `--strict`). | Sempre que houver roteiro pronto para validação numérica e técnica. |

## Agent Loop por nível (execução one-shot)

Classifique a complexidade pelo input antes de escrever, sem pausar o one-shot (assuma defaults de duração `30s` ou `60s` a `150 WPM` quando omitidos e registre no bloco final):

- **Nível 1 (Enxuto, teto de 2 rodadas):** 1 Triple-Hook de `3s`, revisão pontual de oralidade ou roteiro curto de `15s` a `30s`. Escreva direto em `templates/roteiro-decupado-5-colunas.md` (frame `0.0s`, sincronia `palavras_beat ≈ duracao_beat × WPM / 60`, causalidade `Mas / Por isso`, safe zone e 1 CTA único ou loop), rode `python3 scripts/script_check.py <arquivo> --wpm 150 --target-seconds 30` (ou tempo pedido) e valide em `templates/checklist-gate-95-pontos.md`. **Gate (`PASS`):** `>= 95/100` e zero alertas críticos; se reprovar, corrija cirurgicamente apenas os beats abaixo do corte.
- **Nível 2 (Etapas reais, teto de 3 rodadas por etapa):** roteiro de `45s` a `180s`, modo Dark/Faceless denso ou adaptação `1 para 3`. Execute as **5 etapas reais** com gate binário (`PASS` / `CORRIGIR`) e loop cirúrgico só na etapa reprovada:
  1. **Recorte, Orçamento e Final primeiro:** leia `references/algoritmos-e-metricas-2026.md` e `references/estruturas-narrativas-e-duracao.md`; feche plataforma, modo visual, duração alvo (`30s` ou `60s` preferenciais se omitida; `15s` só sob pedido), WPM, ideia única, recompensa final (*Ending-First*) e espinha `Mas / Por isso`. **Gate 1 (`PASS`):** 1 ideia central e micro-arco fechado.
  2. **Gancho `3s` em 3 camadas:** leia `references/engenharia-de-hooks-e-triple-hook.md` e sincronize fala, texto na tela e visual no frame `0.0s`. **Gate 2 (`PASS`):** recompensa `LEADS`, primeira sílaba autossuficiente e promessa fiel ao corpo.
  3. **Miolo, Ritmo Visual e Dark/Faceless:** leia `references/retencao-oralidade-edicao-e-safe-zones.md` e decupe em `templates/roteiro-decupado-5-colunas.md` (valor nos 30% iniciais, virada `8s a 15s`, zero beat estático `> 4s`, tags `[CENA CITADA]`, `[SVG/MOTION]`, `[BLENDER 3D]`, `[POP-UP/MSG]`, safe zone e 1 CTA único ou loop). **Gate 3 (`PASS`):** 5 colunas completas e direção visual literal.
  4. **Oralidade PT-BR, Sincronia por Beat e Áudio:** aplique *Verbal Test*, calibre `palavras_beat ≈ duracao_beat × WPM / 60`, aplique a trava **Anti-Slide Corporativo / Fala de Pessoa Real**, corte muletas/clichês de IA e marque cortes J/L e mixagem. **Gate 4 (`PASS`):** fala natural sem travar ar e zero beat fora do WPM.
  5. **Validação Mecânica e Gate `95/100`:** rode `python3 scripts/script_check.py <arquivo> --wpm 150 --target-seconds <seg> [--strict]` (sem Python, declare estimativa aproximada e revise manualmente) e pontue em `templates/checklist-gate-95-pontos.md`. **Gate 5 (`PASS`):** `>= 95/100` e zero alertas críticos.
- **Nível 3 (Bateria A/B ou Série, teto de 3 rodadas por etapa):** matriz Trial Reels (`5` a `10` hooks em `templates/matriz-de-hooks-e-trial-reels.md`) ou série multi-parte. Execute as 5 etapas do Nível 2 adicionando checagem de variedade real de arquétipos de hook, hipótese testável por variação e consistência rítmica entre variações sobre o corpo fixo.

## Regras transversais inegociáveis

1. **Entrega em 3 camadas:** entregue todo roteiro na tabela de 5 colunas (`Tempo | Fala | Texto na Tela | Visual/B-Roll | Áudio/SFX`).
2. **Abertura `0.0s` fiel ao corpo:** comece na primeira sílaba com dor concreta (`<= 8` palavras), conforme `references/engenharia-de-hooks-e-triple-hook.md`.
3. **Duração alvo, predefinições preferenciais e WPM:** siga o tempo exato informado pelo usuário; sem tempo informado, priorize **`30s` (~75 palavras a 150 WPM)** ou **`60s` / 1 min (~150 palavras a 150 WPM)** (`15s` apenas sob pedido explícito ou micro-prévia). Calibre cada beat em `palavras_beat ≈ duracao_beat × WPM / 60`; ao estourar o total, corte uma ideia secundária inteira ou divida em Parte 2.
4. **Modo Dark/Faceless com direção visual literal:** especifique em `Visual/B-Roll` o que entra na palavra exata com `[CENA CITADA]`, `[SVG/MOTION]`, `[BLENDER 3D]` e `[POP-UP/MSG]` dentro da safe zone.
5. **Anti-Slide Corporativo / Fala de Pessoa Real:** barre frases simétricas de IA na fala (`"não [verbo] por acaso"`, `"virou/viraram o limite exato"`, `"ponto de equilíbrio"`, `"controle no clique"`, `"zero memória"`) e rótulos de PowerPoint em `Texto na Tela` (`< 5S:`, `> 5S:`).
6. **Ancoragem factual:** nunca invente números, resultados ou depoimentos; use `{{SEU_DADO}}` em qualquer lacuna real.
7. **Fronteiras de escopo:** prompts de vídeo IA -> `video-prompts`; vídeos MP4 por código -> `video-code`; direção de arte estática/identidade -> `design-grafico`; carrosséis/stories estáticos -> `insta-conteudo`.

## Autocura e saída limpa

- **Diagnóstico e teste próprio:** valide sempre com `scripts/script_check.py` e *Verbal Test* cronometrado antes de fechar.
- **Saída limpa no teto:** se após o teto de rodadas (`2` no Nível 1; `3` por etapa nos Níveis 2 e 3) ainda houver nota `< 95/100` ou alerta crítico aberto, interrompa o loop e entregue marcado como `REVISAR` / `TETO_ATINGIDO` listando exatamente os beats e critérios abertos.

## Bloco final obrigatório (dúvidas e premissas)

Entregue o roteiro completo em one-shot sem pausar para perguntar. Sempre feche a resposta, após o roteiro e pacote SEO, com um bloco curto **Dúvidas e premissas assumidas** listando: (1) premissas assumidas no one-shot (plataforma, modo visual, duração, WPM, público ou CTA), (2) lacunas marcadas com `{{SEU_DADO}}` e (3) perguntas objetivas que ficaram em aberto para refinar na próxima rodada (se nada ficou em aberto, registre em 1 linha).
