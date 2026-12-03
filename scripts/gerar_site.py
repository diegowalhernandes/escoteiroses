# -*- coding: utf-8 -*-
"""Gera o site estático a partir do conteúdo público do WordPress."""
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "Mozilla/5.0 (compatible; UEBES-static/1.0)"}

STATIC = {
    "logo": "https://escoteiroses.org.br/wp-content/uploads/2023/05/logo.png",
    "favicon": "https://escoteiroses.org.br/wp-content/uploads/2023/06/cropped-43es-32x32.png",
    "icon-jovens": "https://escoteiroses.org.br/wp-content/uploads/2023/05/40-300x300.png",
    "icon-voluntarios": "https://escoteiroses.org.br/wp-content/uploads/2023/05/41-300x300.png",
    "icon-unidades": "https://escoteiroses.org.br/wp-content/uploads/2023/05/42-300x300.png",
    "icon-horas": "https://escoteiroses.org.br/wp-content/uploads/2023/05/43-300x300.png",
    "menu-seja": "https://escoteiroses.org.br/wp-content/uploads/2023/07/Quem_Somos__1_-removebg-preview-150x150.png",
    "menu-institucional": "https://escoteiroses.org.br/wp-content/uploads/2023/07/o-que-fazemos-150x150.png",
    "menu-fazemos": "https://escoteiroses.org.br/wp-content/uploads/2023/07/seja-escoteiro-150x150.png",
    "menu-escoteiro": "https://escoteiroses.org.br/wp-content/uploads/2023/07/fale-conosco-150x150.png",
    "cta": "https://escoteiroses.org.br/wp-content/uploads/2023/08/Frame-5-4.png",
}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read()


def save_asset(url, relative):
    dest = ROOT / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 400:
        return relative.replace("\\", "/")
    try:
        data = fetch(url)
        if not data or data[:1] in (b"<", b"{"):
            raise ValueError("resposta inesperada")
        dest.write_bytes(data)
        return relative.replace("\\", "/")
    except Exception as error:
        print("imagem remota:", url, error)
        return url


def clean(value):
    text = re.sub(r"<[^>]+>", " ", value or "")
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def featured(item):
    media = ((item.get("_embedded") or {}).get("wp:featuredmedia") or [None])[0]
    if not isinstance(media, dict):
        return ""
    sizes = (media.get("media_details") or {}).get("sizes") or {}
    for key in ("medium_large", "large", "medium", "full"):
        if sizes.get(key, {}).get("source_url"):
            return sizes[key]["source_url"]
    return media.get("source_url") or ""


def pack(path):
    items = []
    for item in json.loads(Path(path).read_text(encoding="utf-8")):
        title = clean(item["title"]["rendered"])
        excerpt = clean(item["excerpt"]["rendered"])
        if not title:
            title = excerpt
            excerpt = ""
        if excerpt.lower() == title.lower():
            excerpt = ""
        items.append({
            "slug": item["slug"],
            "title": title,
            "excerpt": excerpt,
            "date": item["date"][:10],
            "image": featured(item),
        })
    return items


def page_blocks(url):
    raw = fetch(url).decode("utf-8", "replace")
    main = re.search(r"<main\b[\s\S]*?</main>", raw)
    chunk = main.group(0) if main else raw
    chunk = re.sub(r"<script[\s\S]*?</script>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<style[\s\S]*?</style>", " ", chunk, flags=re.I)
    blocks = []
    skip = {"veja mais", "ver todas", "ver todos", "inscreva-se", "menu"}
    for match in re.finditer(r"<(h[1-4]|p|li)[^>]*>([\s\S]*?)</\1>", chunk, flags=re.I):
        text = clean(match.group(2))
        if not text or text.lower() in skip or len(text) < 2:
            continue
        blocks.append({"tag": match.group(1).lower(), "text": text})
    links = []
    for href, text in re.findall(r'<a[^>]+href="([^"]+\.(?:pdf|docx?|xlsx?))"[^>]*>([\s\S]*?)</a>', chunk, flags=re.I):
        label = clean(text) or href.rsplit("/", 1)[-1]
        links.append({"href": href, "text": label})
    return blocks, links


def br_date(iso):
    year, month, day = iso.split("-")
    return f"{day}/{month}/{year}"


def e(value):
    return escape(value or "", quote=True)


ICONS = {
    "coins": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3c4.4 0 8 1.3 8 3s-3.6 3-8 3-8-1.3-8-3 3.6-3 8-3zm8 6.2V12c0 1.7-3.6 3-8 3s-8-1.3-8-3V9.2c1.8 1.1 4.8 1.8 8 1.8s6.2-.7 8-1.8zM20 14.2V17c0 1.7-3.6 3-8 3s-8-1.3-8-3v-2.8c1.8 1.1 4.8 1.8 8 1.8s6.2-.7 8-1.8z"/></svg>',
    "flag": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h2v18H5V3zm2 1 12 4-12 4V4z"/></svg>',
    "user": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 12a4 4 0 1 0-4-4 4 4 0 0 0 4 4zm0 2c-4 0-8 2-8 4v2h16v-2c0-2-4-4-8-4z"/></svg>',
    "facebook": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 9h3V6h-3c-2.2 0-4 1.8-4 4v2H8v3h2v7h3v-7h3l1-3h-4V10c0-.6.4-1 1-1z"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10a4 4 0 0 1 4 4v10a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V7a4 4 0 0 1 4-4zm10 2H7a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2zm-5 3.2A3.8 3.8 0 1 1 8.2 12 3.8 3.8 0 0 1 12 8.2zm0 1.6A2.2 2.2 0 1 0 14.2 12 2.2 2.2 0 0 0 12 9.8zM17.4 6.4a1 1 0 1 1-1 1 1 1 0 0 1 1-1z"/></svg>',
    "x": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h4.2l3.3 4.6L15.6 4H20l-6.1 7.3L20.4 20h-4.2l-3.6-5-4.4 5H4l6.6-7.6L4 4z"/></svg>',
    "whatsapp": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 0 0-7.7 13.5L3 21l4.7-1.2A9 9 0 1 0 12 3zm5.2 12.7c-.2.6-1.2 1.1-1.7 1.2s-1.3.2-4.2-.9-3.6-3.3-3.7-3.5-.9-1.2-.9-2.3.6-1.6.8-1.8.5-.4.7-.4h.5c.2 0 .4 0 .6.5s.7 1.7.8 1.8.1.3 0 .5-.2.4-.4.6-.3.3-.1.6.9 1.5 1.9 2.1 1.2.6 1.4.5.4-.1.6-.4.7-.8.9-1.1.4-.2.6-.1 1.6.8 1.8.9.4.3.5.4.1.6-.1 1.2z"/></svg>',
    "linkedin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 9H4V20h2.5V9zM5.2 4A1.6 1.6 0 1 0 5.2 7.2 1.6 1.6 0 0 0 5.2 4zM20 20h-2.5v-5.6c0-1.6-.6-2.6-2-2.6a2.2 2.2 0 0 0-2 1.5 2 2 0 0 0-.1.9V20H11V9h2.4v1.5a3.4 3.4 0 0 1 3-1.7c2.2 0 3.6 1.4 3.6 4.4V20z"/></svg>',
    "youtube": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23 12.2s0-3.2-.4-4.6a3 3 0 0 0-2.1-2.1C18.9 5 12 5 12 5s-6.9 0-8.5.5a3 3 0 0 0-2.1 2.1C1 9 1 12.2 1 12.2s0 3.2.4 4.6a3 3 0 0 0 2.1 2.1C5.1 19.4 12 19.4 12 19.4s6.9 0 8.5-.5a3 3 0 0 0 2.1-2.1c.4-1.4.4-4.6.4-4.6zM9.8 15.5v-6.6l6.3 3.3-6.3 3.3z"/></svg>',
}


def header(prefix, active):
    def href(path):
        return e(prefix + path)

    def item(key, label, image, links):
        lis = []
        for text, url, external in links:
            if url:
                extra = ' target="_blank" rel="noopener"' if external else ""
                lis.append(f'<li><a href="{e(url) if external else href(url)}"{extra}>{e(text)}</a></li>')
            else:
                lis.append(f'<li><span class="muted">{e(text)}</span></li>')
        return f'''
        <div class="menu-item">
          <button type="button" aria-expanded="false">{label} <i class="caret"></i></button>
          <div class="dropdown">
            <div class="dropdown-inner">
              <img src="{href(image)}" alt="">
              <ul>
                {''.join(lis)}
              </ul>
            </div>
          </div>
        </div>'''

    seja = item("seja", "SEJA ESCOTEIRO", "assets/img/menu-seja.png", [
        ("Seja Escoteiro", "seja-escoteiro.html", False),
    ])
    institucional = item("institucional", "INSTITUCIONAL", "assets/img/menu-institucional.png", [
        ("Primórdios do Escotismo Capixaba", "primordios.html", False),
        ("Distritos Escoteiros", "distritos.html", False),
        ("Equipe Regional", "equipe.html", False),
        ("Política de Tratamento de Dados", "https://escoteiroses.org.br/wp-content/uploads/2024/06/Politica_de_tratamento_de_dados.pdf", True),
        ("Fale Conosco", "fale-conosco.html", False),
    ])
    fazemos = item("fazemos", "O QUE FAZEMOS", "assets/img/menu-fazemos.png", [
        ("Destaques", "", False),
        ("Próximos Eventos", "eventos.html", False),
        ("Noticias", "noticias.html", False),
    ])
    ja = item("ja", "JÁ SOU ESCOTEIRO", "assets/img/menu-escoteiro.png", [
        ("Downloads", "downloads.html", False),
        ("Pré-inscrição", "pre-inscricao.html", False),
    ])
    return f'''
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="site-header">
  <div class="wrap header-bar">
    <a class="logo" href="{href("index.html")}"><img src="{href("assets/img/logo.png")}" alt="Escoteiros do Brasil – Espírito Santo"></a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-label="Abrir menu"><span></span></button>
    <nav class="nav" aria-label="Principal">
      {seja}{institucional}{fazemos}{ja}
    </nav>
    <div class="tools">
      <span class="tool">{ICONS["coins"]} DOE</span>
      <span class="tool">{ICONS["flag"]} ENG</span>
      <a class="tool" href="https://paxtu.escoteiros.org.br/" target="_blank" rel="noopener">{ICONS["user"]} PAXTU</a>
    </div>
  </div>
</header>'''


def footer(prefix):
    social = [
        ("Facebook", "https://www.facebook.com/escoteiros.es", "facebook"),
        ("Instagram", "https://www.instagram.com/escoteiros_capixabas/", "instagram"),
        ("X", "https://twitter.com/EscoteirosES", "x"),
        ("WhatsApp", "https://api.whatsapp.com/send?phone=5527997582263", "whatsapp"),
        ("LinkedIn", "https://www.linkedin.com/company/escoteiros-do-brasil-esp%C3%ADrito-santo/", "linkedin"),
        ("YouTube", "https://www.youtube.com/@escoteirosdobrasil-espirit1661", "youtube"),
    ]
    icons = "\n".join(
        f'<a href="{e(url)}" target="_blank" rel="noopener" aria-label="{e(label)}">{ICONS[key]}</a>'
        for label, url, key in social
    )
    contato = e(prefix + "fale-conosco.html")
    return f'''
<footer class="site-footer">
  <div class="social">{icons}</div>
  <h2>2023 Escoteiros do Brasil - Todos os direitos reservados</h2>
  <nav class="footer-links" aria-label="Rodapé">
    <a href="https://www.escoteiros.org.br/" target="_blank" rel="noopener">Sobre nós</a>
    <a href="https://www.escoteiros.org.br/" target="_blank" rel="noopener">Perguntas Frequentes</a>
    <a href="{contato}">Contato</a>
    <a href="https://www.escoteiros.org.br/" target="_blank" rel="noopener">Programa de Integridade</a>
  </nav>
</footer>'''


def shell(prefix, title, active, body, description):
    css = e(prefix + "css/style.css")
    js = e(prefix + "js/main.js")
    icon = e(prefix + "assets/img/favicon.png")
    return f'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <link rel="icon" href="{icon}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&family=Roboto:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{css}">
</head>
<body>
{header(prefix, active)}
<main id="conteudo">
{body}
</main>
{footer(prefix)}
<script src="{js}"></script>
</body>
</html>
'''


def card(item, prefix, folder):
    href = e(prefix + f"{folder}/{item['slug']}.html")
    image = item.get("local_image") or ""
    media = f'<img src="{e(prefix + image)}" alt="">' if image else '<div class="ph"></div>'
    excerpt = f'<p>{e(item["excerpt"])}</p>' if item["excerpt"] else ""
    return f'''
<article class="card">
  <a href="{href}">{media}</a>
  <div class="body">
    <h3><a href="{href}">{e(item["title"])}</a></h3>
    <hr class="rule">
    {excerpt}
    <a class="btn" href="{href}">Veja Mais</a>
  </div>
</article>'''


def prose(blocks):
    parts = []
    for block in blocks:
        tag = block["tag"] if block["tag"] in {"h2", "h3", "h4", "p", "li"} else "p"
        if tag == "h1":
            tag = "h2"
        parts.append(f"<{tag}>{e(block['text'])}</{tag}>")
    return "\n".join(parts)


def write(path, html):
    dest = ROOT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    print("ok", path)


def main():
    assets = {}
    jobs = [("assets/img/" + name + (".png" if not name.endswith("cta") else ".png"), url) for name, url in STATIC.items()]
    # cta is png already
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(save_asset, url, rel): rel for rel, url in [
            ("assets/img/logo.png", STATIC["logo"]),
            ("assets/img/favicon.png", STATIC["favicon"]),
            ("assets/img/icon-jovens.png", STATIC["icon-jovens"]),
            ("assets/img/icon-voluntarios.png", STATIC["icon-voluntarios"]),
            ("assets/img/icon-unidades.png", STATIC["icon-unidades"]),
            ("assets/img/icon-horas.png", STATIC["icon-horas"]),
            ("assets/img/menu-seja.png", STATIC["menu-seja"]),
            ("assets/img/menu-institucional.png", STATIC["menu-institucional"]),
            ("assets/img/menu-fazemos.png", STATIC["menu-fazemos"]),
            ("assets/img/menu-escoteiro.png", STATIC["menu-escoteiro"]),
            ("assets/img/cta.png", STATIC["cta"]),
        ]}
        for future in as_completed(futures):
            assets[futures[future]] = future.result()

    news = pack(r"C:\Users\beetles\AppData\Local\Temp\ueb-noticias.json")
    events = pack(r"C:\Users\beetles\AppData\Local\Temp\ueb-eventos.json")

    image_jobs = []
    for folder, items in (("noticias", news), ("eventos", events)):
        for item in items:
            if not item["image"]:
                item["local_image"] = ""
                continue
            ext = ".jpg" if ".jpg" in item["image"].lower() else ".png"
            rel = f"assets/img/{folder}/{item['slug']}{ext}"
            image_jobs.append((item, rel))

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(save_asset, item["image"], rel): item for item, rel in image_jobs}
        rel_by_id = {id(item): rel for item, rel in image_jobs}
        for future in as_completed(futures):
            item = futures[future]
            result = future.result()
            item["local_image"] = "" if result.startswith("http") else rel_by_id[id(item)]

    pages = {
        "seja-escoteiro.html": ("Seja Escoteiro", "https://escoteiroses.org.br/seja-escoteiro/", "seja"),
        "primordios.html": ("Os primórdios do Escotismo Capixaba", "https://escoteiroses.org.br/os-primordios-do-escotismo-capixaba/", "institucional"),
        "distritos.html": ("Distritos Escoteiros", "https://escoteiroses.org.br/distritos-escoteiros/", "institucional"),
        "equipe.html": ("Equipe Regional", "https://escoteiroses.org.br/equipe-regional-2/", "institucional"),
        "fale-conosco.html": ("Fale Conosco", "https://escoteiroses.org.br/fale-conosco/", "institucional"),
        "downloads.html": ("Downloads", "https://escoteiroses.org.br/downloads/", "ja"),
        "pre-inscricao.html": ("Processo de pré-inscrição", "https://escoteiroses.org.br/processo-de-pre-inscricao/", "ja"),
    }
    scraped = {}
    for filename, (title, url, _active) in pages.items():
        try:
            blocks, links = page_blocks(url)
        except Exception as error:
            print("pagina falhou", url, error)
            blocks, links = [], []
        scraped[filename] = {"title": title, "blocks": blocks, "links": links}
        print(filename, "blocos", len(blocks), "links", len(links))

    cta = assets.get("assets/img/cta.png", "assets/img/cta.png")
    home_cards_news = "\n".join(card(item, "", "noticia") for item in news[:6])
    home_cards_events = "\n".join(card(item, "", "evento") for item in events[:6])
    home = f'''
<section class="hero">
  <video autoplay muted loop playsinline poster="{e(cta)}">
    <source src="https://www.escoteiros.org.br/wp-content/themes/escoteiros-theme/video/video-home.mp4" type="video/mp4">
  </video>
  <div class="overlay"></div>
  <div class="hero-content">
    <h1>Escotismo!</h1>
    <h2>Educação para a vida.</h2>
    <p>Venha fazer parte deste Movimento que já conta com mais de 57 milhões de pessoas em todo o mundo.</p>
  </div>
</section>
<section class="stats">
  <div class="wrap stats-grid">
    <article class="stat">
      <img src="assets/img/icon-jovens.png" alt="">
      <strong data-count="692" data-delimiter=".">0</strong>
      <span>jovens atendidos</span>
    </article>
    <article class="stat">
      <img src="assets/img/icon-voluntarios.png" alt="">
      <strong data-count="305" data-delimiter=".">0</strong>
      <span>voluntários</span>
    </article>
    <article class="stat">
      <img src="assets/img/icon-unidades.png" alt="">
      <strong data-count="14">0</strong>
      <span>unidades escoteiras</span>
    </article>
    <article class="stat">
      <img src="assets/img/icon-horas.png" alt="">
      <strong data-count="36600" data-delimiter=".">0</strong>
      <span>Horas estimadas de trabalho de voluntariado em 2023</span>
    </article>
  </div>
</section>
<section class="section" id="noticias">
  <div class="wrap">
    <h2>Notícias</h2>
    <div class="cards">{home_cards_news}</div>
    <p class="center-btn"><a class="btn" href="noticias.html">Ver todas</a></p>
  </div>
</section>
<section class="section" id="eventos">
  <div class="wrap">
    <h2>Eventos</h2>
    <div class="cards">{home_cards_events}</div>
    <p class="center-btn"><a class="btn" href="eventos.html">Ver todos</a></p>
  </div>
</section>
<section class="cta" style="background-image:url('{e(cta)}')">
  <div>
    <h2>Pré Inscrição</h2>
    <p>Pré Inscrição</p>
    <a class="btn" href="pre-inscricao.html">Inscreva-se</a>
  </div>
</section>'''
    write("index.html", shell("", "UEB – ES – Escoteiros do Brasil – Espírito Santo", "", home, "Escoteiros do Brasil no Espírito Santo. Educação para a vida."))

    news_body = f'''<section class="page"><div class="wrap"><h1>Notícias</h1><div class="cards">{"".join(card(item, "", "noticia") for item in news)}</div></div></section>'''
    events_body = f'''<section class="page"><div class="wrap"><h1>Eventos</h1><div class="cards">{"".join(card(item, "", "evento") for item in events)}</div></div></section>'''
    write("noticias.html", shell("", "Notícias – UEB – ES", "fazemos", news_body, "Notícias da Região Escoteira do Espírito Santo."))
    write("eventos.html", shell("", "Eventos – UEB – ES", "fazemos", events_body, "Próximos eventos da Região Escoteira do Espírito Santo."))

    for filename, data in scraped.items():
        active = pages[filename][2]
        extra = ""
        blocks = data["blocks"]
        if filename == "downloads.html" and data["links"]:
            rows = "\n".join(
                f'<a class="download" href="{e(link["href"])}" target="_blank" rel="noopener"><span>{e(link["text"])}</span><small>Abrir</small></a>'
                for link in data["links"]
            )
            extra = f'<div class="downloads">{rows}</div>'
            blocks = [b for b in blocks if b["tag"].startswith("h")]
        if filename == "fale-conosco.html":
            extra = '''
<form class="form" action="#" method="post">
  <label>Nome<input name="nome" required autocomplete="name"></label>
  <label>E-mail<input name="email" type="email" required autocomplete="email"></label>
  <label>Telefone<input name="telefone" autocomplete="tel"></label>
  <label>Mensagem<textarea name="mensagem" rows="6" required></textarea></label>
  <button class="btn" type="submit">ENVIAR</button>
  <p class="note">Mensagem guardada só nesta tela. O envio por e-mail entra quando o PHP estiver ligado.</p>
</form>'''
        body = f'''<section class="page"><div class="wrap"><h1>{e(data["title"])}</h1><div class="prose">{prose(blocks)}</div>{extra}</div></section>'''
        write(filename, shell("", f'{data["title"]} – UEB – ES', active, body, data["title"]))

    for folder, items, back, back_label in (
        ("noticia", news, "noticias.html", "Notícias"),
        ("evento", events, "eventos.html", "Eventos"),
    ):
        for item in items:
            image = ""
            if item.get("local_image"):
                image = f'<img class="cover" src="../{e(item["local_image"])}" alt="">'
            excerpt = f'<p>{e(item["excerpt"])}</p>' if item["excerpt"] else ""
            body = f'''<section class="page"><div class="wrap detail">
              <p class="meta">{e(br_date(item["date"]))}</p>
              <h1>{e(item["title"])}</h1>
              {image}
              {excerpt}
              <p><a class="btn" href="../{back}">Voltar para {e(back_label)}</a></p>
            </div></section>'''
            write(f"{folder}/{item['slug']}.html", shell("../", f'{item["title"]} – UEB – ES', "fazemos", body, item["excerpt"] or item["title"]))

    payload = {"noticias": news, "eventos": events, "paginas": scraped}
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "conteudo.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("conteudo.json")


if __name__ == "__main__":
    main()
