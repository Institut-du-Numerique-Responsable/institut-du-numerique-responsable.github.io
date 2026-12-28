<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-blanc.svg">
    <img src="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-couleur.svg" alt="Institut du Numérique Responsable" width="300">
  </picture>
</p>

🇬🇧 [English version](README.en.md)

# Site de l'Institut du Numérique Responsable sur GitHub Pages

Ce dépôt publie <https://institut-du-numerique-responsable.github.io/>, la page de présentation des projets open source de l'INR en six langues : français, anglais, allemand, néerlandais, espagnol et italien.

## Source du contenu

Le contenu vient du profil GitHub de l'organisation : les fichiers `profile/README*.md` du dépôt [`.github`](https://github.com/Institut-du-Numerique-Responsable/.github). Modifiez ces fichiers, pas les pages HTML de ce dépôt. Le script `outils/build.py` les lit et reconstruit le site.

## Ce que ce site apporte

La page de profil vit sur `github.com`, un domaine que l'INR ne contrôle pas. Ce site reprend le même contenu sur un domaine où l'INR peut déclarer :

- les six versions linguistiques de la page (`hreflang`) ;
- un `sitemap.xml` et un `robots.txt` à la racine du domaine ;
- un `llms.txt` pour les moteurs à IA ;
- des données structurées (organisation, questions fréquentes).

Le `robots.txt` de la racine vaut aussi pour les sites de projet publiés sous ce domaine. Il déclare leurs sitemaps.

## Reconstruire le site

```sh
python3 outils/build.py
```

Le script lit les sources sur la branche `main` du dépôt `.github`, les rend en HTML par l'API Markdown de GitHub et écrit les pages à la racine. Python 3 suffit, sans dépendance. Pour travailler sur une copie locale du profil :

```sh
python3 outils/build.py --source ../org-profile/profile
```

Validez ensuite les fichiers modifiés et poussez : GitHub Pages sert la branche `main`.

L'image de partage `assets/og.png` vient de `outils/og.html` :

```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --hide-scrollbars --force-device-scale-factor=1 --window-size=1200,630 \
  --screenshot="$PWD/assets/og.png" "file://$PWD/outils/og.html"
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `index.html`, `en/`, `de/`, `nl/`, `es/`, `it/` | Les six pages, produites par le script |
| `assets/site.css` | Feuille de style unique, sans script ni police téléchargée |
| `sitemap.xml`, `robots.txt` | Déclarations pour les moteurs de recherche |
| `llms.txt`, `llms-full.txt`, `<langue>/llms.txt` | Contenu en texte pour les moteurs à IA |
| `BP-AIR/` | Redirections des anciennes adresses du site AIR vers `architecture-informatique-responsable/` |
| `404.html` | Page d'erreur ; redirige aussi toute adresse `/BP-AIR/…` restante |
| `eb88…d2.txt` | Clé IndexNow du domaine (ne pas supprimer) |
| `google0e77…html` | Fichier de vérification Google Search Console (ne pas supprimer) |

## Licence

Contenu sous licence [CC BY-SA 4.0](LICENSE).
