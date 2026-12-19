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


# L'app d'origine, prise chez son auteur, dans une version précise vérifiée par son empreinte.
ORIGINAL = "https://github.com/DanielOu1208/stardive/releases/download/v0.1.0-beta.2/"
ORIGINAL_PARTS = [
    {"name": "Pilote d'origine", "id": "com.openminis.ictrl.uitests.xctrunner", "version": "1.0",
     "url": ORIGINAL + "iCTRLUITests-Runner.ipa",
     "sha256": "369b1b62318cd42f0214687c45f5cb8be397e266dfa985cb1246e3ebe5cecd2b"},
    {"name": "Stardive", "id": "io.github.danielou1208.stardive", "version": "0.1.0",
     "url": ORIGINAL + "Stardive.ipa",
     "sha256": "c9201d94f8c23c51faf19b1db0ed77636def68abb8e4361d6ef20e91d9bc3c0b"}]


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


# Les textes de siboot qu'on voit pendant l'installation. Ce qui manque reste en anglais.
FR = {
    "Connect the VPN": "Tunnel WireGuard", "Get pairing file": "Jumelage de l'iPhone",
    "Open the device link": "Connexion à l'iPhone", "Sign in to Apple ID": "Compte Apple",
    "Use your imported IPA": "Téléchargement", "Sign the app": "Signature", "Install it": "Installation",
    "Finish setup": "Dernières vérifications",
    "Pair this iPhone": "Jumelle ton iPhone", "Start pairing": "Commencer",
    "Tap Start pairing, then open Settings › Privacy & Security › Developer Mode.":
        "Touche Commencer, puis ouvre Réglages › Confidentialité et sécurité › Mode développeur.",
    "Tap Pair with siboot at the bottom.": "Tout en bas, touche l'option de jumelage avec siboot.",
    "Enter your passcode, then siboot's code.": "Tape le code de ton iPhone, puis celui affiché par siboot.",
    "No Developer Mode in Settings? It appears once pairing starts.":
        "Pas de Mode développeur dans Réglages ? Il apparaît une fois le jumelage commencé.",
    "A Picture in Picture keeps siboot running while you're in Settings, and shows the code.":
        "Une petite fenêtre reste affichée avec le code : ne la ferme pas.",
    "Waiting for Settings": "En attente de Réglages", "Enter the code in Settings": "Tape le code dans Réglages",
    "Enter the new code in Settings": "Tape le nouveau code dans Réglages",
    "Checking Wi-Fi and Loopback": "Vérification du Wi-Fi et du tunnel",
    "Opening the device link": "Connexion à l'iPhone", "Reading the app": "Lecture de l'app", "Signing": "Signature",
    "Packing the app": "Préparation de l'app", "Reading your developer teams": "Lecture de ton compte",
    "Signing in with the saved sign-in": "Connexion avec la session gardée",
    "Registering this iPhone and getting the certificate": "Enregistrement de l'iPhone chez Apple",
    "Turn on Loopback": "Active le tunnel", "Turn on Loopback in WireGuard.": "Active Loopback dans WireGuard.",
    "Join Wi-Fi.": "Connecte-toi au Wi-Fi.", "Join Wi-Fi": "Connecte-toi au Wi-Fi",
    "Set up Loopback": "Configurer le tunnel",
    "Loopback isn't on. Turn it on in WireGuard, then try again.":
        "Le tunnel est éteint. Active Loopback dans WireGuard, puis réessaie.",
    "No connection to the device. Join Wi-Fi and turn on Loopback in WireGuard.":
        "Pas de connexion à l'iPhone. Il faut le Wi-Fi et Loopback activé dans WireGuard.",
    "Close the other app": "Ferme l'autre app",
    "Swipe SideStore and SideInstaller away in the App Switcher.": "Ferme SideStore et SideInstaller dans le multitâche.",
    "The device stopped answering. Turn Loopback off and on, then try again.":
        "L'iPhone ne répond plus. Désactive puis réactive Loopback dans WireGuard, et réessaie.",
    "The device's pairing service doesn't answer. Restart the device, then try again.":
        "L'iPhone ne répond pas. Redémarre-le, puis retape phonambule.",
    "Tap Install again.": "Puis retape phonambule.",
    "Developer Mode is off.": "Le mode développeur est éteint.", "Turn on Developer Mode": "Active le mode développeur",
    "Show Developer Mode in Settings": "Afficher le mode développeur dans Réglages",
    "Turn on Settings › Privacy & Security › Developer Mode.":
        "Réglages › Confidentialité et sécurité › Mode développeur : active-le.",
    "The iPhone restarts. Unlock it and tap Turn On.": "L'iPhone redémarre. Déverrouille-le et touche Activer.",
    "Pairing cancelled.": "Jumelage annulé.", "Sign-in cancelled.": "Connexion annulée.",
    "Out of App IDs": "Limite Apple atteinte",
    "A free Apple ID gets 10 App IDs a week, one per app.": "Un compte Apple gratuit peut enregistrer 10 apps par semaine.",
    "Wait for one to expire, or use another Apple ID.": "Attends quelques jours, ou utilise un autre compte Apple.",
    "Verify the Apple ID's email": "Vérifie l'e-mail du compte Apple",
    "Verify your email at account.apple.com.": "Confirme ton e-mail sur account.apple.com.",
}


def french(text):
    if not isinstance(text, str):
        return text
    if text.startswith("Come back to "):
        return "Reviens dans a-Shell mini."
    if text.startswith("Type siboot in "):
        return "Retape phonambule dans a-Shell mini."
    return FR.get(text, text)


def french_guide(guide):
    if not isinstance(guide, dict):
        return guide
    action = guide.get("action")
    return dict(guide, title=french(guide.get("title")), steps=[french(s) for s in guide.get("steps") or []],
                action=[french(action[0])] + list(action[1:]) if action else action)


def make_app(app_mod, original=False):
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

        def show(self, text):
            super().show(french(text))

        def ask(self, kind, title, message="", *rest, **named):
            for key in ("steps", "notes"):
                if named.get(key):
                    named[key] = [french(line) for line in named[key]]
            if named.get("button"):
                named["button"] = french(named["button"])
            title, message = french(title), french(message)
            if kind == "signin":
                title = "Connexion à Apple"
                message = ("Apple exige un compte pour installer une app hors App Store. Ton mot de passe va "
                           "directement à Apple : ni Phonambule ni son créateur ne le reçoivent, et il n'est pas "
                           "enregistré. Tu peux utiliser un compte Apple créé juste pour ça.")
            elif kind == "code":
                title = "Code envoyé par Apple"
            return super().ask(kind, title, message, *rest, **named)

        def install_run(self, c, custom):
            with self.lock:
                for step in self.i["run"]["steps"]:
                    step["title"] = french(step["title"])
            try:
                return self.install_both(c, custom)
            except app_mod.Cancelled:
                raise
            except app_mod.Failure as e:
                raise app_mod.Failure(french(str(e)), french_guide(e.guide))

        def install_both(self, c, custom):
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
                # La marque reste : si une étape échoue, « Réessayer » reprend les deux apps, pas une seule.
                chosen = self.set_custom(path)
                chosen["phonambule"] = True
                done = super().install_run(c, chosen)
                first = first or done["trust"]
            if not todo:
                self.renew()
            self.prepare()
            with self.lock:
                for step in self.i["run"]["steps"]:
                    step["state"] = app_mod.DONE  # Rien à installer : tout est déjà fait, pas en attente.
            if original:
                notes = ["Sur l'écran d'accueil, ouvre d'abord iCTRLUITests-Runner et accepte ses notifications.",
                         "Ouvre ensuite Stardive, ajoute ta clé OpenRouter (roue dentée) et touche Talk.",
                         "Une demande d'autorisation arrive : appui long dessus, puis Autoriser."]
            else:
                notes = ["Ouvre Phonambule et touche Parler."]
            if first:
                notes.insert(0, "D'abord : Réglages › Général › VPN et gestion de l'appareil › ton compte Apple "
                                "› Faire confiance.")
            if not original:
                notes.append("Version installée : %s." % wanted[-1]["version"])
            notes.append("Après un redémarrage, ou une fois par semaine, tape %s dans a-Shell."
                         % ("phonambule stardive" if original else "phonambule"))
            return {"title": "Stardive est prêt" if original else "Phonambule est prêt", "notes": notes, "trust": first,
                    "open": None if original else "phonambule-app://pret",
                    "lc_certificate": None}

        def newest(self):
            if original:
                self.make_room()
                return ORIGINAL_PARTS
            self.status("Recherche de la dernière version")
            r = sources.client().get(SITE + "/version.json")
            if not r.ok:
                raise app_mod.Failure("Le site de Phonambule ne répond pas. Réessaie dans quelques minutes.")
            v = r.json()
            return [{"name": "Phonambule Pilote", "id": PILOT_ID, "version": v["version"], "url": v["pilote"],
                     "sha256": v["pilote_sha256"]},
                    {"name": "Phonambule", "id": APP_ID, "version": v["version"], "url": v["app"],
                     "sha256": v["app_sha256"]}]

        def make_room(self):
            """Un compte gratuit permet trois apps : les deux versions ne tiennent pas ensemble."""
            ours = {e.bundle_id for e in install.installed() if e.original_id in (PILOT_ID, APP_ID)}
            try:
                present = {a.get("CFBundleIdentifier") for a in services.installed_apps(self.device())}
            except Exception:
                return
            if ours & present:
                raise app_mod.Failure("Supprime d'abord Phonambule et Phonambule Pilote de l'écran d'accueil, puis "
                                      "relance. Pour les remettre plus tard, tape phonambule.")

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
            ids = [part["id"] for part in ORIGINAL_PARTS] if original else (PILOT_ID, APP_ID)
            mine = [e for e in install.installed() if e.original_id in ids]
            for e in mine:
                if e.expires - time.time() < RENEW_BEFORE:
                    self.refresh(e.bundle_id)

        def prepare(self):
            """Les fichiers développeur d'Apple, à remettre après chaque redémarrage."""
            self.status("Préparation de l'iPhone")
            self.jit_device()
            log("phonambule: prêt")

    return Phonambule


def newer_self(sources):
    """Le texte de cette commande sur le site, s'il a changé. Même adresse que la ligne d'installation."""
    try:
        r = sources.client().get(SITE + "/phonambule.py")
        text = r.read().decode("utf-8") if r.ok else ""
        with open(os.path.abspath(__file__), encoding="utf-8") as f:
            if "def load_siboot" not in text or text == f.read():
                return None
        compile(text, __file__, "exec")
        with open(os.path.abspath(__file__), "w", encoding="utf-8") as f:
            f.write(text)
        return text
    except Exception:
        return None  # Sans réseau, la version présente suffit.


def main(updated=False):
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("phonambule : installe, renouvelle ou prépare Phonambule, selon ce qui manque.")
        return 0
    if not load_siboot(os.path.join(HERE, "siboot.zip")):
        print("Installation incomplète. Recolle la ligne du site :")
        print("curl -fsSL %s/i | sh" % SITE)
        return 1
    from siboot import app, main as siboot_main, sources
    text = None if updated else newer_self(sources)
    if text:
        fresh = {"__name__": "phonambule_a_jour", "__file__": os.path.abspath(__file__)}
        exec(compile(text, __file__, "exec"), fresh)
        return fresh["main"](updated=True)
    from siboot.sign import bundle
    sign_test_bundles(bundle)
    original = sys.argv[1:] == ["stardive"]
    app.App = make_app(app, original)
    print("Cette commande va installer deux apps signées avec ton compte Apple,")
    print("et des fichiers développeur d'Apple. Garde a-Shell ouvert.")
    print()
    return siboot_main.main([])


if __name__ == "__main__":
    sys.exit(main())
