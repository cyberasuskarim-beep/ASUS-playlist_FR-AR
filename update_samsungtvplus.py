import re
import urllib.request

SOURCE_URL = (
    "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/"
    "main/playlists/samsungtvplus_fr.m3u"
)
PLAYLIST_FILE = "ASUS-playlist_FR-AR.m3u"

BEGIN_MARKER = "# BEGIN SAMSUNG_TV_PLUS"
END_MARKER = "# END SAMSUNG_TV_PLUS"

# Laissez vide [] pour inclure toutes les chaînes Samsung TV Plus,
# ou indiquez les noms / mots-clés (en minuscules) des chaînes à garder,
# exemple : ["bfm", "tf1", "action"]
SELECTED_CHANNELS: list[str] = []


def download_playlist(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        return response.read().decode("utf-8", errors="replace")


def extract_entries(m3u_content: str) -> list[str]:
    lines = [line.strip() for line in m3u_content.splitlines() if line.strip()]
    entries: list[str] = []
    index = 0

    while index < len(lines):
        line = lines[index]
        if line.startswith("#EXTINF"):
            extinf = line
            props: list[str] = []
            cursor = index + 1

            while (
                cursor < len(lines)
                and lines[cursor].startswith("#")
                and not lines[cursor].startswith("#EXTINF")
            ):
                props.append(lines[cursor])
                cursor += 1

            if cursor < len(lines) and not lines[cursor].startswith("#"):
                stream_url = lines[cursor]
                entry_block = "\n".join([extinf, *props, stream_url])

                if not SELECTED_CHANNELS or any(
                    keyword in extinf.lower() for keyword in SELECTED_CHANNELS
                ):
                    entries.append(entry_block)

                index = cursor
        index += 1

    return entries


def replace_samsung_block(playlist_path: str, new_entries: list[str]) -> None:
    with open(playlist_path, "r", encoding="utf-8") as file:
        original_text = file.read()

    pattern = re.compile(
        rf"({re.escape(BEGIN_MARKER)}\r?\n).*?(\r?\n{re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )

    if not pattern.search(original_text):
        raise RuntimeError(
            f"Les balises '{BEGIN_MARKER}' et '{END_MARKER}' sont introuvables "
            f"dans '{playlist_path}'."
        )

    updated_body = "\n".join(new_entries)
    replacement = rf"\g<1>{updated_body}\g<2>"
    new_text, replacements = pattern.subn(replacement, original_text, count=1)

    if replacements != 1:
        raise RuntimeError("Impossible de remplacer le bloc Samsung TV Plus.")

    with open(playlist_path, "w", encoding="utf-8") as file:
        file.write(new_text)


def main() -> None:
    raw_content = download_playlist(SOURCE_URL)
    if not raw_content.strip().startswith("#EXTM3U"):
        raise ValueError("Le contenu distant n'est pas un fichier M3U valide.")

    entries = extract_entries(raw_content)
    if not entries:
        raise ValueError("Aucune chaîne trouvée dans la source Samsung.")

    replace_samsung_block(PLAYLIST_FILE, entries)
    print(f"{len(entries)} chaîne(s) Samsung mise(s) à jour dans {PLAYLIST_FILE}.")


if __name__ == "__main__":
    main()
