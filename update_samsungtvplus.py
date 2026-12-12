import re
import urllib.request

SOURCE_URL = (
    "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/"
    "main/playlists/samsungtvplus_fr.m3u"
)
PLAYLIST_FILE = "ASUS-playlist_FR-AR.m3u"

BEGIN_MARKER = "# BEGIN SAMSUNG_TV_PLUS"
END_MARKER = "# END SAMSUNG_TV_PLUS"
CUSTOM_GROUP = "Doc+"

SELECTED_CHANNELS: set[str] = {
    name.strip().lower()
    for name in [
        "BBC Earth",
        "Faites entrer l'accusé",
        "L'effet papillon",
        "La Vie",
        "Adrenaline Spica Life",
        "Terra Mater Wild",
        "100% Docs Crime",
        "Au coeur du danger",
        "BFM Grands Reportages",
        "Bons Plans et Arnaques",
        "Brut",
        "C'est pas sorcier",
        "Cap Terre",
        "Crime - Rakuten TV",
        "Crimes Enquêtes Faits Divers",
        "Cuisine Ouverte",
        "Destination Nature",
        "Docs & enquêtes by Society+",
        "Enquêtes de Choc",
        "Epicurieux avec Jamy",
        "Homicide",
        "IntoCrime",
        "Invitation au voyage",
        "J'irai dormir chez vous",
        "Juste Pour Rire",
        "La Maison France 5",
        "Les secrets de nos régions",
        "Mayday: Catastrophe Aérienne",
        "Mission Intervention",
        "NatureTime",
        "River Monsters",
        "RMC alerte secours",
        "RMC Découverte",
        "RMC Life",
        "RMC MECANIC",
        "RMC MYSTERE",
        "RMC Story",
        "RMC TALK INFO",
        "RMC Wow",
        "Tech & Co",
        "Top Gear",
        "TV5 Monde Voyage",
        "TV5 MONDE+ Chefs",
        "Un Village Français",
        "Voyages & Saveurs",
        "Ça Chauffe en Cuisine",
    ]
}


def set_group_title(extinf_line: str, group_name: str) -> str:
    """Remplace ou ajoute group-title="..." dans la ligne #EXTINF."""
    if re.search(r'group-title="[^"]*"', extinf_line):
        return re.sub(r'group-title="[^"]*"', f'group-title="{group_name}"', extinf_line, count=1)
    if "," in extinf_line:
        meta, title = extinf_line.split(",", 1)
        return f'{meta} group-title="{group_name}",{title}'
    return extinf_line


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
            extinf = set_group_title(line, CUSTOM_GROUP)
            channel_name = extinf.split(",", 1)[-1].strip().lower()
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

                if channel_name in SELECTED_CHANNELS:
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
        raise ValueError("Aucune des chaînes sélectionnées n'a été trouvée.")

    replace_samsung_block(PLAYLIST_FILE, entries)
    print(f"{len(entries)} chaîne(s) Samsung mise(s) à jour avec group-title=\"{CUSTOM_GROUP}\".")


if __name__ == "__main__":
    main()
