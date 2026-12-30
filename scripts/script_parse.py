"""Padrões, parsers de tabela/texto e utilitários para script_check.py."""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from typing import Any

WPM_PROFILES = (130, 150, 170)

WEAK_OPENING_PATTERNS: list[tuple[str, str]] = [
    (r"^\s*(oi|ola|olá|fala|e\s+ai|e\s+aí|bom\s+dia|boa\s+tarde|boa\s+noite)\b", "saudacao na abertura"),
    (r"^\s*(pessoal|galera|gente|turma|amigos)\b", "vocativo generico na abertura"),
    (r"\b(tudo\s+bem|como\s+voces\s+estao|como\s+vocês\s+estão)\b", "pergunta social de abertura"),
    (r"\b(no\s+video\s+de\s+hoje|nesse\s+video|neste\s+video|hoje\s+eu\s+vou|hoje\s+vou\s+falar|vim\s+falar|vim\s+trazer)\b", "anuncio lento de tema"),
    (r"^\s*(eu|meu|minha|meus|minhas)\b", "abertura centrada em 'Eu/Meu'"),
]

AI_CLICHE_PATTERNS: list[tuple[str, str]] = [
    (r"\bno\s+mundo\s+atual\b", "no mundo atual"),
    (r"\bem\s+um\s+cenario\s+cada\s+vez\s+mais\b|\bem\s+um\s+cenário\s+cada\s+vez\s+mais\b", "em um cenario cada vez mais"),
    (r"\bdescubra\s+o\s+segredo\b", "descubra o segredo"),
    (r"\bvale\s+ressaltar\b", "vale ressaltar"),
    (r"\bmergulhe\s+fundo\b", "mergulhe fundo"),
    (r"\bdivisor\s+de\s+aguas\b|\bdivisor\s+de\s+águas\b", "divisor de aguas"),
    (r"\bdesbloquear\s+o\s+potencial\b|\bdesbloqueie\s+seu\s+potencial\b", "desbloquear o potencial"),
    (r"\btransformar\s+sua\s+jornada\b|\bsua\s+jornada\b", "jornada (cliche de IA)"),
    (r"\bnao\s+e\s+sobre\b[^.!?\n]{1,60}\be\s+sobre\b|\bnão\s+é\s+sobre\b[^.!?\n]{1,60}\bé\s+sobre\b", "estrutura 'nao e sobre X, e sobre Y'"),
    (r"\brevolucionario\b|\brevolucionário\b|\bdisruptivo\b|\bsinergia\b|\bholistico\b|\bholístico\b", "jargao/cliche de IA"),
    (r"\balavancar\b|\bpotencializar\s+resultados\b", "verbo corporativo/IA"),
    (r"\bfica\s+ate\s+o\s+final\b|\bfica\s+até\s+o\s+final\b|\bfique\s+ate\s+o\s+final\b|\bfique\s+até\s+o\s+final\b", "promessa vazia 'fica ate o final'"),
    (r"\bse\s+gostou.{0,20}curte\b|\bentao\s+e\s+isso\s+pessoal\b|\bentão\s+é\s+isso\s+pessoal\b", "despedida que derruba retencao"),
]


ANTI_SLIDE_SPEECH_PATTERNS: list[tuple[str, str]] = [
    (r"\bn[aã]o\s+(?:se\s+)?[a-zà-ÿ]{2,}\s+por\s+acaso\b", "frase simetrica de IA ('nao [verbo] por acaso')"),
    (r"\bvir(?:ou|aram)\s+o\s+limite\s+exato\b", "frase simetrica de IA ('virou/viraram o limite exato')"),
    (r"\bponto\s+de\s+equil[ií]brio\b", "frase de slide corporativo ('ponto de equilibrio')"),
    (r"\bcontrole\s+no\s+clique\b", "frase de slide corporativo ('controle no clique')"),
    (r"\bzero\s+mem[oó]ria\b", "frase de slide corporativo ('zero memoria')"),
]

SLIDE_LABEL_PATTERNS: list[tuple[str, str]] = [
    (r"(?:^|[\s|/])[<>≤≥]\s*\d+(?:[.,]\d+)?\s*[a-zA-Z%]*\s*:", "rotulo de PowerPoint comparativo (ex.: '< 5S:', '> 5S:')"),
    (r"(?:^|[\s|/])(?:slide|topico|tópico|etapa|fase|bloco)\s*\d*\s*:", "rotulo de PowerPoint estrutural ('Slide/Topico/Etapa:')"),
]

AND_THEN_PATTERN = re.compile(r"\b(e\s+entao|e\s+então|e\s+depois|e\s+ai\s+depois|e\s+aí\s+depois)\b", re.IGNORECASE)
TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:[-'][A-Za-zÀ-ÖØ-öø-ÿ0-9]+)*")
TIME_RANGE_RE = re.compile(
    r"(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*(?:seg(?:undos?)?|s)?\s*(?:[-\u2013\u2014]|a|ate|até)\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*(?:seg(?:undos?)?|s)?",
    re.IGNORECASE,
)
PAUSE_RE = re.compile(
    r"(?:\[\s*pausa\s+(\d+(?:[.,]\d+)?)\s*s?\s*\]|\(\s*pausa\s+(\d+(?:[.,]\d+)?)\s*s?\s*\))",
    re.IGNORECASE,
)
YOU_RE = re.compile(r"\b(voce|você|voces|vocês|seu|sua|seus|suas|te|ti|contigo|ce|cê)\b", re.IGNORECASE)
ME_RE = re.compile(r"\b(eu|meu|minha|meus|minhas|comigo)\b", re.IGNORECASE)
BRACKET_RE = re.compile(r"\[[^\]]*\]")
MD_DECOR_RE = re.compile(r"[*_`~]+")
PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")


def extract_pauses_s(text: str) -> float:
    """Extrai e soma pausas explicitas em rubricas como [pausa 0.2s] ou (pausa 0,5s)."""
    total = 0.0
    for match in PAUSE_RE.finditer(text):
        val = match.group(1) or match.group(2)
        if not val:
            continue
        try:
            total += float(val.replace(",", "."))
        except ValueError:
            continue
    return round(total, 2)


def strip_for_speech(text: str) -> str:
    """Remove rubricas [..], pausas (pausa ...), marcadores Markdown e placeholders para contagem."""
    cleaned = BRACKET_RE.sub(" ", text)
    cleaned = PAUSE_RE.sub(" ", cleaned)
    cleaned = PLACEHOLDER_RE.sub("dado", cleaned)
    cleaned = MD_DECOR_RE.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def count_words(text: str) -> int:
    """Conta palavras faladas aproximadas em PT-BR."""
    return len(TOKEN_RE.findall(strip_for_speech(text)))


def parse_time_range(raw: str) -> tuple[float | None, float | None, float | None]:
    """Converte '0:00-0:03', '0:00 a 0:03', '1:05-1:10' ou '0,5s-3,5s' em (inicio_s, fim_s, duracao_s)."""
    cleaned = raw.replace("`", "").strip()
    match = TIME_RANGE_RE.search(cleaned)
    if not match:
        return None, None, None
    m1, s1, m2, s2 = match.groups()
    start = (float(m1) * 60.0 if m1 else 0.0) + float(s1.replace(",", "."))
    end = (float(m2) * 60.0 if m2 else 0.0) + float(s2.replace(",", "."))
    if end < start:
        return start, end, -1.0
    duration = end - start
    return start, end, duration


def _split_md_table_row(line: str) -> list[str] | None:
    """Divide uma linha de tabela Markdown respeitando pipes escapados e tabelas sem barra inicial."""
    stripped = line.strip()
    if not stripped or not re.search(r"(?<!\\)\|", stripped):
        return None
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if re.search(r"(?<!\\)\|$", stripped):
        stripped = stripped[:-1]
    parts = re.split(r"(?<!\\)\|", stripped)
    return [c.replace(r"\|", "|").strip() for c in parts]


def parse_markdown_table_beats(text: str) -> list[dict[str, Any]]:
    """Extrai beats de tabela Markdown (prioriza colunas Tempo e Fala)."""
    lines = text.splitlines()
    beats: list[dict[str, Any]] = []
    headers: list[str] = []
    in_table = False

    for line in lines:
        cells = _split_md_table_row(line)
        if cells is None:
            if in_table:
                in_table = False
                headers = []
            continue
        if not headers:
            lower = [c.lower() for c in cells]
            if any("tempo" in c or "time" in c for c in lower) and any("fala" in c or "locu" in c or "spoken" in c for c in lower):
                headers = lower
                in_table = True
            continue

        if all(set(c.replace(":", "").replace("-", "").strip()) == set() for c in cells):
            continue

        row: dict[str, Any] = {"tempo": "", "fala": "", "texto_tela": "", "visual": "", "audio": ""}
        for idx, cell in enumerate(cells):
            if idx >= len(headers):
                break
            h = headers[idx]
            if "tempo" in h or "time" in h:
                row["tempo"] = cell
            elif "fala" in h or "locu" in h or "spoken" in h:
                row["fala"] = cell
            elif "texto" in h or "tela" in h or "screen" in h:
                row["texto_tela"] = cell
            elif "visual" in h or "roll" in h or "camera" in h or "câmera" in h:
                row["visual"] = cell
            elif "audio" in h or "áudio" in h or "sfx" in h or "som" in h:
                row["audio"] = cell

        if row["fala"] or row["visual"]:
            start, end, dur = parse_time_range(row["tempo"])
            row["start_s"] = start
            row["end_s"] = end
            row["duration_s"] = dur
            beats.append(row)

    return beats


def parse_plain_text_beats(text: str) -> list[dict[str, Any]]:
    """Extrai beats de texto corrido ignorando cabecalhos e listas de metadados."""
    beats: list[dict[str, Any]] = []
    for block in re.split(r"\n\s*\n+", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        content_lines = [
            ln for ln in lines
            if not ln.startswith("#")
            and not ln.startswith("```")
            and not ln.startswith("|")
            and not re.match(r"^[-*]\s+\*\*[^*]+:\*\*", ln)
        ]
        if not content_lines:
            continue
        joined = " ".join(content_lines)
        if count_words(joined) == 0:
            continue
        beats.append({
            "tempo": "",
            "fala": joined,
            "texto_tela": "",
            "visual": "",
            "audio": "",
            "start_s": None,
            "end_s": None,
            "duration_s": None,
        })
    return beats


def load_beats(path: Path) -> tuple[str, list[dict[str, Any]], str]:
    """Carrega roteiro em JSON, tabela Markdown ou texto puro."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(raw)
        items = data.get("beats", []) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("JSON invalido: esperado uma lista de beats ou objeto com chave 'beats'.")
        beats: list[dict[str, Any]] = []
        def _str_field(obj: dict[str, Any], *keys: str) -> str:
            for k in keys:
                if k in obj:
                    val = obj[k]
                    return "" if val is None else str(val)
            return ""

        for item in items:
            if not isinstance(item, dict):
                continue
            tempo = _str_field(item, "tempo", "time")
            start, end, dur = parse_time_range(tempo)
            if item.get("duration_s") is not None:
                raw_dur = item["duration_s"]
                if isinstance(raw_dur, bool):
                    raise ValueError(f"duration_s invalido (booleano): {raw_dur}")
                dur = float(raw_dur)
                if not math.isfinite(dur):
                    raise ValueError(f"duration_s invalido (nao finito): {raw_dur}")
            beats.append({
                "tempo": tempo,
                "fala": _str_field(item, "fala", "spoken"),
                "texto_tela": _str_field(item, "texto_tela", "on_screen_text"),
                "visual": _str_field(item, "visual", "b_roll"),
                "audio": _str_field(item, "audio", "sfx"),
                "start_s": start,
                "end_s": end,
                "duration_s": dur,
            })
        return "json", beats, raw

    table_beats = parse_markdown_table_beats(raw)
    if table_beats:
        return "markdown_table", table_beats, raw

    return "plain_text", parse_plain_text_beats(raw), raw


def split_sentences(text: str) -> list[str]:
    cleaned = strip_for_speech(text)
    if not cleaned:
        return []
    return [s.strip() for s in re.split(r"[.!?]+", cleaned) if count_words(s) > 0]

def render_text_report(source_path: Path, source_format: str, result: dict[str, Any]) -> str:
    m = result["metrics"]
    lines = [
        f"STATUS: {result['status']} | Arquivo: {source_path} ({source_format})",
        f"Palavras faladas: {m['total_words']} | Pausas explicitas: {m['total_pauses_s']}s | Beats: {m['total_beats']}",
        (
            "Duracao estimada: "
            f"{m['estimated_duration_s']['130']}s (130 WPM) | "
            f"{m['estimated_duration_s']['150']}s (150 WPM) | "
            f"{m['estimated_duration_s']['170']}s (170 WPM)"
        ),
        (
            f"Sincronia ({result['target_wpm']} WPM): tabela {m['table_total_s']}s vs. "
            f"fala+pausas {m['speech_plus_pauses_s']}s | "
            f"subpreenchidos: {len(m['underfilled_beats'])} | superlotados: {len(m['overfilled_beats'])}"
        ),
        (
            f"Hook inicial: {m['hook_words']} palavras (~{m['hook_estimated_s']}s em "
            f"{result['target_wpm']} WPM)"
        ),
        (
            f"Oralidade: {m['sentence_count']} frases, media {m['avg_words_per_sentence']} "
            f"palavras/frase | voce/seu: {m['you_count']} vs. eu/meu: {m['me_count']}"
        ),
    ]

    if result.get("target_seconds") is not None:
        lines.append(
            f"Alvo de duracao: {result['target_seconds']:.1f}s "
            f"(tolerancia +/-{result['target_tolerance_s']:.1f}s)"
        )

    if result["errors"]:
        lines.append("\nERROS CRITICOS:")
        for err in result["errors"]:
            lines.append(f"  - [{err['code']}] {err['message']}")

    if result["warnings"]:
        lines.append("\nALERTAS:")
        for warn in result["warnings"]:
            lines.append(f"  - [{warn['code']}] {warn['message']}")

    if not result["errors"] and not result["warnings"]:
        lines.append("\nNenhum erro ou alerta encontrado.")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Valida roteiros de video curto em PT-BR (Markdown, texto ou JSON) "
            "checando WPM, sincronia de tempo por beat, hook <= 3s, beats estaticos > 4s, abertura fraca e cliches de IA."
        )
    )
    parser.add_argument("input_file", help="Caminho do arquivo de roteiro (.md, .txt ou .json).")
    parser.add_argument(
        "--wpm",
        type=int,
        default=150,
        help="Ritmo alvo em palavras por minuto (100 a 240; perfis padrao: 130, 150, 170).",
    )
    parser.add_argument(
        "--target-seconds",
        type=float,
        default=None,
        help="Duracao alvo em segundos (ex.: 30 ou 60). Valida tabela e fala+pausas com tolerancia max(2.0, alvo*0.10).",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=("text", "json"),
        default="text",
        help="Formato de saida (padrao: text).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Atalho para --format json.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Retorna codigo de saida 1 tambem quando houver alertas.",
    )
    return parser
