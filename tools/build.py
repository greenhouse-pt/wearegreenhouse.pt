#!/usr/bin/env python3
"""Monta o site estático a partir das páginas guardadas em source/.

Uso: python3 tools/build.py
Lê source/*.html (+ pastas *_files) e escreve index.html, <slug>/index.html e assets/.
"""
import hashlib
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
ASSETS = ROOT / "assets"
DOMAIN = "https://wearegreenhouse.pt"

# prefixo do nome do ficheiro guardado -> slug
PAGES = {
    "Greenhouse _": "",
    "About _": "about",
    "Joining _": "joining",
    "Learning _": "learning",
    "FAQ _": "faq",
    "Contact _": "contact-us",
    "Privacy Policy _": "privacy-policy",
}
SLUGS = [s for s in PAGES.values() if s]
KEEP = {"site.js", "overrides.css", "favicon.png"}
SKIP_EXT = {".js", ".html", ".htm"}
FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:'
    'ital,wght@0,300;0,400;0,500;0,600;0,700;1,300;1,400;1,500;1,600;1,700&display=swap">\n'
)
OLD_HOSTS = r"https?://(?:www\.)?wearegreenhouse\.pt|https?://[a-z0-9-]+\.squarespace\.com"


def copy_assets(files_dir: Path) -> dict:
    """Copia os assets da página para assets/; devolve {nome original: nome final}."""
    names = {}
    for f in sorted(files_dir.iterdir()):
        if not f.is_file() or f.suffix.lower() in SKIP_EXT:
            continue
        clean = re.sub(r"[^A-Za-z0-9._-]", "-", f.name.replace("+", "-"))
        clean = re.sub(r"-+", "-", clean)
        dest = ASSETS / clean
        digest = hashlib.md5(f.read_bytes()).hexdigest()
        if dest.exists() and hashlib.md5(dest.read_bytes()).hexdigest() != digest:
            dest = ASSETS / f"{dest.stem}-{digest[:6]}{dest.suffix}"
        if not dest.exists():
            shutil.copy2(f, dest)
        names[f.name] = dest.name
    return names


def build_page(html_file: Path, slug: str) -> None:
    files_dir = html_file.with_name(html_file.stem + "_files")
    names = copy_assets(files_dir)
    html = html_file.read_text(encoding="utf-8")

    # referências à pasta _files -> /assets/
    prefixes = {f"./{files_dir.name}/", f"./{quote(files_dir.name)}/"}
    for name, final in sorted(names.items(), key=lambda kv: -len(kv[0])):
        for p in prefixes:
            for variant in {name, quote(name), name.replace("&", "&amp;")}:
                html = html.replace(p + variant, f"/assets/{final}")

    # scripts (ficam só os dados estruturados), iframes e comentários do browser
    html = re.sub(
        r"<script\b(?![^>]*application/ld\+json)[^>]*>.*?</script>", "", html, flags=re.S | re.I
    )
    html = re.sub(r"<iframe\b.*?</iframe>", "", html, flags=re.S | re.I)
    html = re.sub(r"<!-- saved from url=.*?-->", "", html)
    # ficheiros que o browser não guardou: usa-se assets/ se lá estiverem, senão a imagem sai
    for p in prefixes:
        for missing in sorted(set(re.findall(re.escape(p) + r'([^"]+)', html))):
            if (ASSETS / missing).exists():
                html = html.replace(p + missing, f"/assets/{missing}")
            else:
                print(f"  imagem em falta, retirada: {missing}  (página: {html_file.name})")
                html = re.sub(r"<img\b[^>]*" + re.escape(p + missing) + r"[^>]*>", "", html)

    # carrinho flutuante da loja: não existe na versão estática
    html = re.sub(r'<div id="floatingCart".*?</a>\s*</div>', "", html, flags=re.S)

    # tipos de letra: Poppins via Google Fonts em vez do CDN da plataforma
    html = re.sub(r"@font-face\s*\{[^}]*(?:squarespace|sqspcdn)[^}]*\}", "", html)
    html = re.sub(r"<style[^>]*>\s*</style>", "", html)
    html = re.sub(r'\sdata-(?:block-css|block-scripts|current-context|current-styles)="[^"]*"', "", html)
    html = re.sub(r'("image":")//images\.squarespace-cdn\.com[^"]*', rf"\g<1>{DOMAIN}/assets/Greenhouse_Thin_01.png", html)

    # imagens: usar só o src local
    html = re.sub(r'\s(?:srcset|data-src|data-image|data-loader)="[^"]*"', "", html)
    html = re.sub(r'\sloading="lazy"', ' loading="lazy" decoding="async"', html)

    # ligações internas
    html = re.sub(rf'(href=")(?:{OLD_HOSTS})/?(")', r"\1/\2", html)
    html = re.sub(rf'(href=")(?:{OLD_HOSTS})/', r"\1/", html)
    html = re.sub(r'href="/home/?"', 'href="/"', html)
    html = re.sub(r'href="/home/?(#[^"]*)"', r'href="\1"', html)
    for s in SLUGS:
        html = re.sub(rf'href="/{s}/?(#[^"]*)?"', rf'href="/{s}/\1"', html)

    # cabeçalho: canónico, ícone, imagem de partilha, restos da plataforma
    page_url = f"{DOMAIN}/{slug + '/' if slug else ''}"
    html = re.sub(r'<link rel="canonical"[^>]*>', f'<link rel="canonical" href="{page_url}">', html)
    html = re.sub(r'(<meta property="og:url" content=")[^"]*', rf"\g<1>{page_url}", html)
    html = re.sub(r'<link rel="(?:preconnect|dns-prefetch|image_src)"[^>]*>', "", html)
    html = re.sub(
        r'<link rel="(?:shortcut )?icon"[^>]*>',
        '<link rel="icon" type="image/png" href="/assets/favicon.png">',
        html,
    )
    logo = f"{DOMAIN}/assets/Greenhouse_Thin_01.png"
    html = re.sub(
        r'(<meta (?:property|name|itemprop)="(?:og:image|twitter:image|image|thumbnailUrl)" content=")[^"]*',
        rf"\g<1>{logo}",
        html,
    )
    html = re.sub(rf"(?:{OLD_HOSTS})(?=[/\"'&<\s])", DOMAIN, html)

    html = html.replace(
        "</body>", '<script src="/assets/site.js" defer></script>\n</body>', 1
    )
    html = html.replace("</head>", FONTS + '<link rel="stylesheet" href="/assets/overrides.css">\n</head>', 1)

    out = ROOT / slug / "index.html" if slug else ROOT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    left = sorted(set(re.findall(r"https?://[a-z0-9.-]*(?:squarespace|sqspcdn)[a-z0-9.-]*", html)))
    print(f"{out.relative_to(ROOT)}  ({len(html)//1024} KB)  externos: {left}")


def main() -> int:
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.iterdir():  # recomeçar do zero, mantendo o que é nosso
        if old.name not in KEEP:
            old.unlink()
    # uma página por slug: se houver várias cópias guardadas, vale a mais recente
    chosen = {}
    for html_file in sorted(SRC.glob("*.html"), key=lambda f: f.stat().st_mtime):
        slug = next((s for p, s in PAGES.items() if html_file.name.startswith(p)), None)
        if slug is None:
            print(f"ignorado: {html_file.name}")
            continue
        if slug in chosen:
            print(f"  cópia antiga ignorada: {chosen[slug].name}")
        chosen[slug] = html_file
    for slug, html_file in sorted(chosen.items()):
        build_page(html_file, slug)
    found = len(chosen)
    for css in ASSETS.glob("*.css"):
        text = css.read_text(encoding="utf-8")
        clean = re.sub(r"@font-face\s*\{[^}]*(?:squarespace|sqspcdn)[^}]*\}", "", text)
        if clean != text:
            css.write_text(clean, encoding="utf-8")
    (ROOT / ".nojekyll").touch()
    return 0 if found == len(PAGES) else 1


if __name__ == "__main__":
    sys.exit(main())
