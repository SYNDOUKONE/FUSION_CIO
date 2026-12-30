# Installateur Windows CIO Fusion

Ce dossier permet de construire un installateur Windows complet avec Python 3.12 embarqué, les dépendances backend et le frontend déjà compilé. Les machines d’utilisation n’ont pas besoin d’installer Python ou Node.js.

## Prérequis sur la machine de construction

- Windows 10 ou 11 64 bits.
- Python 3.12 64 bits.
- Node.js et npm.
- Inno Setup 6 pour produire le `setup.exe`.
- Connexion Internet pour télécharger Python et les wheels Windows.

## Construction

Depuis la racine du dépôt :

```bat
py -3.12 windows/build_installer.py
```

Le script construit le frontend, télécharge Python Embed et les dépendances Windows, prépare le runtime, puis compile :

```text
dist-windows/CIO-FUSION-Setup-Windows.exe
```

Si Inno Setup n’est pas dans le PATH, définissez `INNO_SETUP_ISCC` avec le chemin complet de `ISCC.exe`.

Pour préparer et tester le runtime sans compiler l’installateur :

```bat
py -3.12 windows/build_installer.py --prepare-only
dist-windows\runtime\python.exe dist-windows\runtime\launcher.py
```

## Contenu et confidentialité

L’installateur ne contient ni les classeurs Excel sources, ni `data/`, ni `.env`, ni `node_modules`. Les données utilisateur sont créées dans `%USERPROFILE%\CIO Fusion\data`. Le serveur écoute uniquement sur `127.0.0.1`.

Le dossier `dist-windows/` est généré et ignoré par Git. Le build doit être exécuté sous Windows ; il ne peut pas être compilé ou validé dans un environnement Linux.
