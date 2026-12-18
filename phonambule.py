#!/usr/bin/env python3
"""La commande `phonambule` pour a-Shell : installe, renouvelle et prépare Phonambule.

Elle s'appuie sur siboot (github.com/FrizzleM/siboot), téléchargé à sa source, à une version
précise vérifiée par son empreinte. Ce fichier ne contient que ce qui est propre à Phonambule.
Le compte Apple est demandé par siboot et n'est envoyé qu'à Apple ; rien ne passe par nous."""

import hashlib
import os
import sys
import time

SITE = "https://felx011-7.github.io/phonambule-app"
SIBOOT_SHA256 = "fd50b37c58dda08b1e30a1e63e62191a69754ca8125df10b71c6c00367a32781"
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".phonambule")
RENEW_BEFORE = 3 * 86400
PILOT_ID, APP_ID = "io.phonambule.ictrl.uitests.xctrunner", "io.phonambule.phonambule"


def load_siboot(path):
    """Refuse toute autre version que celle qui a été relue."""
    try:
        with open(path, "rb") as f:
            found = hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return False
    if found != SIBOOT_SHA256:
        return False
    for name in [m for m in sys.modules if m == "siboot" or m.startswith("siboot.")]:
        del sys.modules[name]
    sys.path.insert(0, path)
    return True


def sign_test_bundles(bundle):
    """Le pilote contient un module .xctest. Il doit être signé comme un framework et porter
    l'identifiant du pilote, sinon iOS refuse de le charger."""
    if getattr(bundle, "phonambule", False):
        return
    bundle.phonambule = True
    kind, sign = bundle.bundle_kind, bundle.sign

    def bundle_kind(name):
        return bundle.FRAMEWORK if name.endswith(".xctest") else kind(name)

    def sign_aligned(ipa, plan, out_path, *rest, **named):
        main = ipa.main_app()
        for b in ipa.bundles():
            if b.dir.endswith(".xctest") and main.dir in plan.bundles:
                ipa.write_info(b.dir, dict(b.info, CFBundleIdentifier=plan.bundles[main.dir].new_id))
        return sign(ipa, plan, out_path, *rest, **named)

    bundle.bundle_kind, bundle.sign = bundle_kind, sign_aligned


def make_app(app_mod):
    from siboot import catalog, install, sources
    from siboot.device import jit, services
    from siboot.log import line as log

    class Phonambule(app_mod.App):
        launched = False

        def refresh_catalog(self):
            super().refresh_catalog()
            if self.launched:
                return
            self.launched = True
            with self.lock:
                self.i["custom"] = {"path": "", "name": "Phonambule", "bundle_id": APP_ID, "version": "",
                                    "size": 0, "recognized": None, "phonambule": True}
                self.i["choice"] = {"build": catalog.CUSTOM, "channel": catalog.STABLE, "version": None}
            self.start_install()

        def confirm(self, title, message, button):
            # Déjà accepté en lançant la commande, qui annonce les deux.
            if title == "Use an App ID?" or title.startswith("Download the Developer Disk Image"):
                return True
            return super().confirm(title, message, button)

        def ask(self, kind, title, message="", *rest, **named):
            if kind == "signin":
                title = "Connexion à Apple"
                message = ("Apple exige un compte pour installer une app hors App Store. Ton mot de passe va "
                           "directement à Apple : ni Phonambule ni son créateur ne le reçoivent, et il n'est pas "
                           "enregistré. Tu peux utiliser un compte Apple créé juste pour ça.")
            elif kind == "code":
                title = "Code envoyé par Apple"
            return super().ask(kind, title, message, *rest, **named)

        def install_run(self, c, custom):
            if not (custom or {}).get("phonambule"):
                return super().install_run(c, custom)
            wanted = self.newest()
            todo = [part for part in wanted if not self.up_to_date(part)]
            first = False
            for part in todo:
                path = self.fetch(part)
                with self.lock:
                    self.i["run"]["name"] = part["name"]
                    for step in self.i["run"]["steps"]:
                        step["state"] = app_mod.PENDING
                done = super().install_run(c, self.set_custom(path))
                first = first or done["trust"]
            if not todo:
                self.renew()
            self.prepare()
            notes = ["Ouvre Phonambule et touche Parler."]
            if first:
                notes.insert(0, "D'abord : Réglages › Général › VPN et gestion de l'appareil › ton compte Apple "
                                "› Faire confiance.")
            notes.append("Après un redémarrage, ou une fois par semaine, tape phonambule dans a-Shell.")
            return {"title": "Phonambule est prêt", "notes": notes, "trust": first, "open": "phonambule-app://pret",
                    "lc_certificate": None}

        def newest(self):
            self.status("Recherche de la dernière version")
            r = sources.client().get(SITE + "/version.json")
            if not r.ok:
                raise app_mod.Failure("Le site de Phonambule ne répond pas. Réessaie dans quelques minutes.")
            v = r.json()
            return [{"name": "Phonambule Pilote", "id": PILOT_ID, "version": v["version"], "url": v["pilote"],
                     "sha256": v["pilote_sha256"]},
                    {"name": "Phonambule", "id": APP_ID, "version": v["version"], "url": v["app"],
                     "sha256": v["app_sha256"]}]

        def up_to_date(self, part):
            e = next((e for e in install.installed() if e.original_id == part["id"]), None)
            if e is None or e.version != part["version"]:
                return False
            try:
                present = [a.get("CFBundleIdentifier") for a in services.installed_apps(self.device())]
            except Exception:
                return False
            return e.bundle_id in present

        def fetch(self, part):
            os.makedirs(catalog.downloads_dir(), exist_ok=True)
            dest = os.path.join(catalog.downloads_dir(), part["id"] + ".ipa")
            _, found = catalog.fetch(part["url"], dest, lambda done, total: self.progress(
                "Téléchargement de %s" % part["name"], done * 100 // max(total, 1)))
            if found != part["sha256"]:
                os.remove(dest)
                raise app_mod.Failure("%s : le fichier reçu n'est pas celui publié." % part["name"])
            return dest

        def renew(self):
            mine = [e for e in install.installed() if e.original_id in (PILOT_ID, APP_ID)]
            for e in mine:
                if e.expires - time.time() < RENEW_BEFORE:
                    self.refresh(e.bundle_id)

        def prepare(self):
            """Les fichiers développeur d'Apple, à remettre après chaque redémarrage."""
            self.status("Préparation de l'iPhone")
            self.jit_device()
            log("phonambule: prêt")

    return Phonambule


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("phonambule : installe, renouvelle ou prépare Phonambule, selon ce qui manque.")
        return 0
    if not load_siboot(os.path.join(HERE, "siboot.zip")):
        print("Installation incomplète. Recolle la ligne du site :")
        print("curl -fsSL %s/i | sh" % SITE)
        return 1
    from siboot import app, main as siboot_main
    from siboot.sign import bundle
    sign_test_bundles(bundle)
    app.App = make_app(app)
    print("Phonambule va installer deux apps signées avec ton compte Apple,")
    print("et des fichiers développeur d'Apple. Garde a-Shell ouvert.")
    print()
    return siboot_main.main([])


if __name__ == "__main__":
    sys.exit(main())
