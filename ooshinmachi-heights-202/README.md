# Ooshinmachi Heights 202 — HTML guest manual

Static HTML export of the public Notion guest manual:

https://spotted-catmint-89e.notion.site/Ooshinmachi-Heights-202-1ae4045d98a88027aaf4e1062b0625fd

Open `index.html` in a browser. Subpages are linked from the home grid and the sidebar.

To regenerate after the Notion source changes:

```bash
python3 ooshinmachi-heights-202/build.py
```

`build.py` fetches the public Notion pages (caching JSON under `/tmp/notion-export`) and downloads images into `assets/`.
