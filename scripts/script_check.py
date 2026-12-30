#!/usr/bin/env python3
"""Validador deterministico de roteiros de video curto em PT-BR (stdlib).

Analisa roteiros em Markdown (tabela 5 colunas ou texto corrido), texto puro
ou JSON, verificando:
- contagem de palavras faladas (ignorando rubricas [entre colchetes]);
- extracao de pausas explicitas ([pausa 0.2s], [pausa 0,5s]) somadas ao tempo real;
- duracao estimada em 130, 150 e 170 WPM e sincronia com tempo marcado na tabela;
- beats subpreenchidos (ar morto) ou superlotados (fala atropelada);
- tamanho e tempo do hook inicial (meta <= 3s / ~8 palavras);
- blocos/beats estaticos > 4s sem mudanca visual;
- aberturas fracas ("Oi pessoal", "Eu", saudacoes);
- cliches de IA em PT-BR e trava Anti-Slide Corporativo / Fala de Pessoa Real;
- oralidade, comprimento de frases, travessoes e razao voce/eu.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from script_parse import (
    AI_CLICHE_PATTERNS,
    AND_THEN_PATTERN,
    ANTI_SLIDE_SPEECH_PATTERNS,
    BRACKET_RE,
    MD_DECOR_RE,
    ME_RE,
    PAUSE_RE,
    PLACEHOLDER_RE,
    SLIDE_LABEL_PATTERNS,
    TIME_RANGE_RE,
    TOKEN_RE,
    WEAK_OPENING_PATTERNS,
    WPM_PROFILES,
    YOU_RE,
    build_parser,
    count_words,
    extract_pauses_s,
    load_beats,
    parse_markdown_table_beats,
    parse_plain_text_beats,
    parse_time_range,
    render_text_report,
    split_sentences,
    strip_for_speech,
)

def analyze_script(
    beats: list[dict[str, Any]],
    raw_text: str,
    target_wpm: int,
    target_seconds: float | None = None,
) -> dict[str, Any]:
    """Executa auditoria completa sobre os beats extraidos."""
    spoken_blocks = [strip_for_speech(b["fala"]) for b in beats if strip_for_speech(b["fala"])]
    full_spoken = " ".join(spoken_blocks)
    total_words = count_words(full_spoken)
    total_pauses_s = round(sum(extract_pauses_s(b["fala"]) for b in beats), 2)

    durations_wpm = {
        str(wpm): round((total_words / wpm) * 60.0, 1) if wpm > 0 else 0.0
        for wpm in WPM_PROFILES
    }
    target_duration_s = round((total_words / target_wpm) * 60.0, 1) if target_wpm > 0 else 0.0
    speech_plus_pauses_s = round(target_duration_s + total_pauses_s, 1)

    valid_durs = [b["duration_s"] for b in beats if b.get("duration_s") is not None and b["duration_s"] > 0]
    if valid_durs:
        table_total_s = round(sum(valid_durs), 1)
    else:
        valid_ends = [b["end_s"] for b in beats if b.get("end_s") is not None and b["end_s"] > 0]
        table_total_s = round(valid_ends[-1], 1) if valid_ends else 0.0

    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    if total_words == 0:
        errors.append({"code": "EMPTY_SCRIPT", "message": "Nenhuma fala valida encontrada no roteiro."})

    # Sincronia global de duracao da tabela vs. fala + pausas
    if table_total_s > 0 and total_words > 0:
        mismatch_ratio = abs(speech_plus_pauses_s - table_total_s) / table_total_s
        ideal_spoken_s = max(table_total_s - total_pauses_s, 0.0)
        ideal_words = round((ideal_spoken_s * target_wpm) / 60.0)
        word_delta = ideal_words - total_words
        if word_delta > 0:
            delta_hint = f"faltam ~{word_delta} palavras"
        elif word_delta < 0:
            delta_hint = f"sobram ~{abs(word_delta)} palavras"
        else:
            delta_hint = "contagem alinhada"

        mismatch_msg = (
            f"Tabela marca {table_total_s:.1f}s, mas fala+pausas somam {speech_plus_pauses_s:.1f}s "
            f"em {target_wpm} WPM ({delta_hint} para cravar o tempo)."
        )
        if mismatch_ratio > 0.20:
            errors.append({"code": "DURATION_MISMATCH", "message": mismatch_msg})
        elif mismatch_ratio > 0.10:
            warnings.append({"code": "DURATION_MISMATCH", "message": mismatch_msg})

    # Duracao alvo real (--target-seconds)
    target_tolerance_s: float | None = None
    if target_seconds is not None and target_seconds > 0:
        target_tolerance_s = round(max(2.0, target_seconds * 0.10), 2)
        issues: list[str] = []
        if table_total_s > 0:
            table_diff = round(table_total_s - target_seconds, 1)
            if abs(table_diff) > target_tolerance_s:
                issues.append(f"tabela marca {table_total_s:.1f}s (diferenca {table_diff:+.1f}s)")
        if total_words > 0:
            speech_diff = round(speech_plus_pauses_s - target_seconds, 1)
            if abs(speech_diff) > target_tolerance_s:
                ideal_spoken_target_s = max(target_seconds - total_pauses_s, 0.0)
                ideal_target_words = round((ideal_spoken_target_s * target_wpm) / 60.0)
                target_word_delta = ideal_target_words - total_words
                if target_word_delta > 0:
                    w_hint = f"faltam ~{target_word_delta} palavras"
                elif target_word_delta < 0:
                    w_hint = f"sobram ~{abs(target_word_delta)} palavras"
                else:
                    w_hint = "contagem alinhada"
                issues.append(
                    f"fala+pausas somam {speech_plus_pauses_s:.1f}s "
                    f"(diferenca {speech_diff:+.1f}s; {w_hint} em {target_wpm} WPM)"
                )
        if issues:
            errors.append({
                "code": "TARGET_DURATION_MISMATCH",
                "message": (
                    f"Duracao fora do alvo de {target_seconds:.1f}s "
                    f"(tolerancia +/-{target_tolerance_s:.1f}s): "
                    + "; ".join(issues)
                    + "."
                ),
            })

    # Hook inicial
    hook_text = spoken_blocks[0] if spoken_blocks else ""
    hook_words = count_words(hook_text)
    hook_est_s = round((hook_words / target_wpm) * 60.0, 1) if target_wpm > 0 else 0.0
    hook_time_s = beats[0].get("duration_s") if beats else None

    if hook_words > 0:
        if (hook_words > 8 and hook_est_s > 3.0) or (hook_time_s is not None and hook_time_s > 3.0):
            ref = f"~{hook_est_s}s em {target_wpm} WPM"
            if hook_time_s is not None and hook_time_s > 3.0:
                ref += f", tabela marca {hook_time_s:.1f}s"
            errors.append({
                "code": "HOOK_TOO_LONG",
                "message": f"Hook inicial com {hook_words} palavras ({ref}). Meta: <= 3.0s (~8 palavras).",
            })
        elif hook_words > 8:
            warnings.append({
                "code": "HOOK_OVER_8_WORDS",
                "message": f"Hook inicial com {hook_words} palavras ({hook_est_s}s). Recomendado comprimir para <= 8 palavras.",
            })

    # Abertura fraca (apenas nos primeiros 120 chars da fala)
    opening_sample = hook_text[:120]
    for pattern, label in WEAK_OPENING_PATTERNS:
        if re.search(pattern, opening_sample, re.IGNORECASE):
            errors.append({
                "code": "WEAK_OPENING",
                "message": f"Abertura fraca detectada ({label}): \"{opening_sample[:60]}\".",
            })

    # Beats estaticos > 4s e sincronia individual por beat
    static_beats: list[dict[str, Any]] = []
    underfilled_beats: list[dict[str, Any]] = []
    overfilled_beats: list[dict[str, Any]] = []

    for idx, beat in enumerate(beats, start=1):
        b_words = count_words(beat["fala"])
        b_pauses_s = extract_pauses_s(beat["fala"])
        b_est_s = round(((b_words / target_wpm) * 60.0) + b_pauses_s, 1) if target_wpm > 0 else 0.0
        b_dur = beat.get("duration_s")
        if b_dur is not None and b_dur < 0:
            errors.append({
                "code": "INVALID_TIME_RANGE",
                "message": f"Beat {idx} ({beat.get('tempo')}) tem fim menor que o inicio.",
            })
        effective_s = b_dur if (b_dur is not None and b_dur > 0) else b_est_s
        has_visual = bool(beat.get("visual", "").strip())
        if effective_s > 4.0:
            static_beats.append({
                "beat": idx,
                "tempo": beat.get("tempo") or f"beat {idx}",
                "duracao_s": round(effective_s, 1),
                "tem_visual": has_visual,
            })
            warnings.append({
                "code": "STATIC_BEAT_OVER_4S",
                "message": (
                    f"Beat {idx} ({beat.get('tempo') or 'sem tempo'}) dura ~{effective_s:.1f}s "
                    f"({b_words} palavras). Quebre com corte visual/B-roll a cada 1.5s a 3s."
                ),
            })

        if b_dur is not None and b_dur > 0 and b_words > 0:
            beat_spoken_s = round(((b_words / target_wpm) * 60.0) + b_pauses_s, 1) if target_wpm > 0 else round(b_pauses_s, 1)
            beat_wpm = round((b_words / max(b_dur - b_pauses_s, 0.1)) * 60.0, 1)
            beat_info = {
                "beat": idx,
                "tempo": beat.get("tempo") or f"beat {idx}",
                "duration_s": round(b_dur, 1),
                "words": b_words,
                "beat_pauses_s": b_pauses_s,
                "beat_spoken_s": beat_spoken_s,
                "beat_wpm": beat_wpm,
            }
            if beat_wpm <= target_wpm * 0.80:
                underfilled_beats.append(beat_info)
                warnings.append({
                    "code": "BEAT_UNDERFILLED",
                    "message": (
                        f"Beat {idx} ({beat_info['tempo']}) tem {b_words} palavras em {b_dur:.1f}s "
                        f"({beat_wpm:.0f} WPM abaixo da meta de {target_wpm} WPM; fala+pausas ~{beat_spoken_s:.1f}s), "
                        "gerando ar morto."
                    ),
                })
            elif beat_wpm > target_wpm * 1.32:
                overfilled_beats.append(beat_info)
                warnings.append({
                    "code": "BEAT_OVERFILLED",
                    "message": (
                        f"Beat {idx} ({beat_info['tempo']}) tem {b_words} palavras em {b_dur:.1f}s "
                        f"({beat_wpm:.0f} WPM acima da meta de {target_wpm} WPM; fala+pausas ~{beat_spoken_s:.1f}s), "
                        "fala atropelada para o tempo marcado."
                    ),
                })

    # Cliches de IA em PT-BR
    cliches_found: list[str] = []
    for pattern, label in AI_CLICHE_PATTERNS:
        if re.search(pattern, full_spoken, re.IGNORECASE):
            cliches_found.append(label)
            errors.append({
                "code": "AI_CLICHE_PTBR",
                "message": f"Cliche ou vicio de IA/retencao detectado em PT-BR: '{label}'.",
            })

    # Trava Anti-Slide Corporativo / Fala de Pessoa Real
    anti_slide_hits: list[str] = []
    screen_texts = [strip_for_speech(b.get("texto_tela", "")) for b in beats if b.get("texto_tela", "").strip()]
    full_screen_text = " ".join(screen_texts)
    combined_for_anti_slide = f"{full_spoken} {full_screen_text}".strip()
    for pattern, label in ANTI_SLIDE_SPEECH_PATTERNS:
        if re.search(pattern, combined_for_anti_slide, re.IGNORECASE):
            anti_slide_hits.append(label)
            errors.append({
                "code": "ANTI_SLIDE_CORPORATE_SPEECH",
                "message": f"Trava Anti-Slide Corporativo / Fala de Pessoa Real acionada: {label}. Reescreva como fala humana natural.",
            })

    slide_labels_found: list[dict[str, Any]] = []
    for idx, beat in enumerate(beats, start=1):
        screen_raw = MD_DECOR_RE.sub("", beat.get("texto_tela", "")).strip()
        if not screen_raw:
            continue
        for pattern, label in SLIDE_LABEL_PATTERNS:
            match = re.search(pattern, screen_raw, re.IGNORECASE)
            if match:
                slide_labels_found.append({
                    "beat": idx,
                    "tempo": beat.get("tempo") or f"beat {idx}",
                    "excerpt": match.group(0).strip(),
                    "rule": label,
                })
                errors.append({
                    "code": "CORPORATE_SLIDE_LABEL",
                    "message": (
                        f"Beat {idx} ({beat.get('tempo') or 'sem tempo'}) tem rotulo de PowerPoint em Texto na Tela "
                        f"('{match.group(0).strip()}': {label}). Use palavras-ancora naturais."
                    ),
                })

    # Conectores "e entao"
    and_then_hits = AND_THEN_PATTERN.findall(full_spoken)
    if and_then_hits:
        warnings.append({
            "code": "AND_THEN_CHAIN",
            "message": f"Encontradas {len(and_then_hits)} ocorrencias de 'e entao/e depois'. Prefira 'Mas' e 'Por isso'.",
        })

    # Oralidade e pontuacao
    if "\u2014" in raw_text or "\u2013" in raw_text:
        warnings.append({
            "code": "DASH_PUNCTUATION",
            "message": "Encontrados travessoes (U+2014 ou U+2013). Prefira virgulas, parenteses ou pontos finais.",
        })

    sentences = split_sentences(full_spoken)
    long_sentences = [
        {"words": count_words(s), "excerpt": s[:70]}
        for s in sentences
        if count_words(s) > 22
    ]
    if long_sentences:
        warnings.append({
            "code": "LONG_SENTENCES",
            "message": f"{len(long_sentences)} frase(s) acima de 22 palavras (risco de droop/falta de ar em locucao).",
        })

    you_count = len(YOU_RE.findall(full_spoken))
    me_count = len(ME_RE.findall(full_spoken))
    if me_count > you_count and me_count >= 3:
        warnings.append({
            "code": "HIGH_EGO_RATIO",
            "message": f"Proporcao eu/voce desequilibrada ({me_count} 'eu/meu' vs. {you_count} 'voce/seu'). Puxe o foco para o espectador.",
        })

    status = "PASS" if not errors else "FAIL"
    return {
        "status": status,
        "target_wpm": target_wpm,
        "target_seconds": target_seconds,
        "target_tolerance_s": target_tolerance_s,
        "metrics": {
            "total_beats": len(beats),
            "total_words": total_words,
            "total_pauses_s": total_pauses_s,
            "estimated_duration_s": durations_wpm,
            "target_duration_s": target_duration_s,
            "table_total_s": table_total_s,
            "speech_plus_pauses_s": speech_plus_pauses_s,
            "hook_words": hook_words,
            "hook_estimated_s": hook_est_s,
            "hook_table_duration_s": hook_time_s,
            "sentence_count": len(sentences),
            "avg_words_per_sentence": round(total_words / len(sentences), 1) if sentences else 0.0,
            "you_count": you_count,
            "me_count": me_count,
            "static_beats_over_4s": static_beats,
            "underfilled_beats": underfilled_beats,
            "overfilled_beats": overfilled_beats,
            "cliches_found": cliches_found,
            "anti_slide_hits": anti_slide_hits,
            "slide_labels_found": slide_labels_found,
        },
        "errors": errors,
        "warnings": warnings,
    }



def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    out_fmt = "json" if args.json else args.output_format

    def _emit_error(message: str) -> int:
        if out_fmt == "json":
            print(json.dumps({"status": "ERROR", "error": message}, ensure_ascii=False, indent=2))
        else:
            print(f"Erro: {message}", file=sys.stderr)
        return 2

    if args.target_seconds is not None and (not math.isfinite(args.target_seconds) or args.target_seconds <= 0):
        return _emit_error(f"--target-seconds deve ser um numero finito maior que 0 (recebido: {args.target_seconds}).")
    if not 100 <= args.wpm <= 240:
        return _emit_error(f"--wpm deve estar entre 100 e 240 (recebido: {args.wpm}).")

    source_path = Path(args.input_file)
    if not source_path.is_file():
        return _emit_error(f"arquivo nao encontrado: {source_path}")

    try:
        source_format, beats, raw_text = load_beats(source_path)
    except Exception as exc:
        return _emit_error(f"Erro ao ler roteiro: {exc}")

    result = analyze_script(beats, raw_text, args.wpm, target_seconds=args.target_seconds)
    result["source_file"] = str(source_path)
    result["source_format"] = source_format
    if out_fmt == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text_report(source_path, source_format, result))

    if result["errors"]:
        return 1
    if args.strict and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
