"""Links e metadados do YouTube.

`parse_url` só aceita endereços do YouTube e devolve IDs validados: o front-end monta o player a
partir do ID, nunca a partir de uma URL livre. Títulos e durações vêm da YouTube Data API v3
(chave em YOUTUBE_API_KEY, só no backend). Sem chave, o título de um vídeo avulso vem do oEmbed
público do YouTube e a duração fica em 0. Só a biblioteca padrão é usada, sem dependência nova.
"""

import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request

from app.core.config import get_settings

API = "https://www.googleapis.com/youtube/v3"
TIMEOUT_SECONDS = 20
MAX_PLAYLIST_VIDEOS = 200
_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_PLAYLIST_ID = re.compile(r"^[A-Za-z0-9_-]{2,64}$")
_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtube-nocookie.com"}
_ISO = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


class YouTubeError(Exception):
    """Falha ao falar com o YouTube, com mensagem que pode ir para a tela."""


def is_configured() -> bool:
    return bool(get_settings().youtube_api_key.strip())


def parse_url(url: str) -> tuple[str | None, str | None]:
    """Devolve (id do vídeo, id da playlist) de um link do YouTube; None no que não houver."""
    try:
        parsed = urllib.parse.urlparse(url.strip())
    except ValueError:
        return None, None
    if parsed.scheme not in ("http", "https") or parsed.hostname not in _HOSTS:
        return None, None
    query = urllib.parse.parse_qs(parsed.query)
    video = None
    if parsed.hostname == "youtu.be":
        video = parsed.path.strip("/").split("/")[0]
    elif parsed.path == "/watch":
        video = (query.get("v") or [None])[0]
    else:
        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] in ("embed", "shorts", "live", "v"):
            video = parts[1]
    playlist = (query.get("list") or [None])[0]
    return (
        video if video and _VIDEO_ID.match(video) else None,
        playlist if playlist and _PLAYLIST_ID.match(playlist) else None,
    )


def iso_minutes(value: str) -> int:
    """Duração ISO 8601 do YouTube ("PT1H2M3S") em minutos inteiros, arredondando para cima."""
    match = _ISO.match(value or "")
    if not match:
        return 0
    days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return math.ceil((((days * 24 + hours) * 60 + minutes) * 60 + seconds) / 60)


def _get(path: str, params: dict) -> dict:
    query = urllib.parse.urlencode({**params, "key": get_settings().youtube_api_key.strip()})
    request = urllib.request.Request(f"{API}/{path}?{query}", headers={"User-Agent": "devtrack"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (400, 403):
            raise YouTubeError("O YouTube recusou o pedido. Confira YOUTUBE_API_KEY e a cota diária da API.") from error
        if error.code == 404:
            raise YouTubeError("Playlist não encontrada. Ela precisa ser pública ou não listada.") from error
        raise YouTubeError(f"O YouTube respondeu com erro {error.code}. Tente de novo em instantes.") from error
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise YouTubeError("Não foi possível falar com o YouTube agora. Tente de novo em instantes.") from error


def fetch_videos(ids: list[str]) -> dict[str, dict]:
    """Título e duração (minutos) de cada vídeo, consultando de 50 em 50."""
    result: dict[str, dict] = {}
    for start in range(0, len(ids), 50):
        data = _get("videos", {"part": "snippet,contentDetails", "id": ",".join(ids[start : start + 50]), "maxResults": 50})
        for item in data.get("items", []):
            result[item["id"]] = {
                "title": item["snippet"]["title"][:200],
                "duration_minutes": iso_minutes(item["contentDetails"].get("duration", "")),
            }
    return result


def fetch_playlist(playlist_id: str) -> tuple[str, list[str]]:
    """Título da playlist e os IDs dos vídeos, na ordem da playlist (até MAX_PLAYLIST_VIDEOS)."""
    info = _get("playlists", {"part": "snippet", "id": playlist_id})
    if not info.get("items"):
        raise YouTubeError("Playlist não encontrada. Ela precisa ser pública ou não listada.")
    title = info["items"][0]["snippet"]["title"][:200]
    ids: list[str] = []
    token = None
    while len(ids) < MAX_PLAYLIST_VIDEOS:
        params = {"part": "contentDetails", "playlistId": playlist_id, "maxResults": 50}
        if token:
            params["pageToken"] = token
        page = _get("playlistItems", params)
        for item in page.get("items", []):
            video_id = item.get("contentDetails", {}).get("videoId", "")
            if _VIDEO_ID.match(video_id) and video_id not in ids:
                ids.append(video_id)
        token = page.get("nextPageToken")
        if not token:
            break
    return title, ids[:MAX_PLAYLIST_VIDEOS]


def oembed_title(video_id: str) -> str | None:
    """Título de um vídeo pelo oEmbed público (não precisa de chave). None se falhar."""
    watch = urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}", safe="")
    request = urllib.request.Request(f"https://www.youtube.com/oembed?url={watch}&format=json", headers={"User-Agent": "devtrack"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            title = json.load(response).get("title")
            return title[:200] if isinstance(title, str) and title.strip() else None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        return None
