#!/bin/sh
# Phonambule. Dans a-Shell mini : curl -fsSL https://felx011-7.github.io/phonambule-app/i | sh
# Pas de exit ni de cd : a-Shell les supporte mal dans un script reçu par un tube.
D="$HOME/Documents"
S=https://raw.githubusercontent.com/FrizzleM/siboot/8ca90ee78e04ef40c2e4909c84e878edb42265e6/ashell/bin/siboot.zip
if [ "$TERM_PROGRAM" != "a-Shell" ]; then
  echo "Colle cette ligne dans a-Shell mini, gratuit sur l'App Store."
else
  mkdir -p "$D/bin" "$D/.phonambule"
  echo "Telechargement..."
  curl -fsSL -o "$D/.phonambule/siboot.zip" "$S"
  curl -fsSL -o "$D/bin/phonambule" "https://felx011-7.github.io/phonambule-app/phonambule.py"
  python3 "$D/bin/phonambule"
fi
