# Matériel OpenBuddy

## Carte principale

**Waveshare ESP32-C6-LCD-1.47, version non tactile**, écran ST7789 172×320,
LED RVB WS2812 et emplacement microSD. Ne pas confondre avec la variante Touch.
Le projet utilise MicroPython `ESP32_GENERIC_C6` 1.29.0, sans compilation C.

Orientation retenue : **landscape 320×172, USB-C à gauche**.

| Fonction | GPIO |
|---|---|
| LCD/SD MOSI | 6 |
| LCD/SD SCLK | 7 |
| LCD CS / DC / RST | 14 / 15 / 21 |
| Rétroéclairage LCD | 22 |
| WS2812 RVB | 8 |
| Bouton BOOT, actif bas | 9 |
| SD CS / MISO | 4 / 5 |

## Contraintes impératives

- Rétroéclairage : **PWM ≤ 50 %**, jamais GPIO22 en sortie simple.
- ST7789 : `INVON`, offset de **34 px** sur l'axe court, RGB565 **octet fort en
  premier** et effacement de toute la RAM 240×320 au changement d'orientation.
- LED : ordre **GRB**, chaque composante reste **< 40**.
- Écran/SD : un seul `machine.SPI`, CS relevés avant changement de fréquence.
  LCD 40 MHz ; SD 100 kHz à l'initialisation puis 8 MHz.
- SD **FAT32**, lecture seule pendant l'animation. Ne jamais reformater une carte
  automatiquement. Le pilote SD natif est utilisé seulement pour l'installation
  USB, firmware interrompu et contrôleur SPI écran libéré.
- Aucun buzzer ou haut-parleur intégré : les sons et notifications sont sur le PC.

Le firmware fonctionne aussi sans assets SD, avec un robot intégré de secours.
Une image 96×104 RGB565 occupe 19 968 octets ; les animations ne sont pas envoyées
en continu depuis le PC.

## Déploiement

Les numéros de port série changent selon le PC :

```powershell
python -m serial.tools.list_ports -v
python -m pc.deploy --port COMX
```

Remplacer `COMX` par le port détecté. L'outil copie les fichiers du firmware sans
effacer les clés Bluetooth ou la SD, puis redémarre la carte. Pour les animations,
voir [animations](animations.md).

## Bluetooth

Le device expose un clavier HID et un service GATT OpenBuddy. L'appairage exige
un appui long BOOT 3 s, la vérification du code, puis un **deuxième appui court**.
Un seul hôte BLE est accepté à la fois. Windows peut conserver la connexion HID
après l'arrêt du pont Python : déconnecter l'ancien hôte avant un nouvel appairage.

## USB série

Le firmware **0.3.0** accepte également les états par le port USB-Serial/JTAG
intégré, sans appairage Bluetooth. Le pont se lance avec
`python -m pc.opencode --serial auto` (ou `--serial COMx`).
Les boutons et le clavier HID ne sont pas exposés par ce transport. Un seul outil
peut ouvrir le port série à la fois : arrêter le pont avant un déploiement, un
transfert d'assets ou une session REPL. L'USB doit être autorisé sur le poste.

Ce mode conserve le brochage, les limites de luminosité et la SD en lecture seule.
Le firmware conserve aussi son transport BLE ; seul le pont lancé avec `--serial`
n'utilise pas Bluetooth. Voir le [guide USB](../distribution/workplace/README-usb.md).

Les identifiants de carte, ports personnels et journaux de diagnostic ne font
pas partie du dépôt public. L'adresse BLE réelle se découvre avec `pc.buddy scan`.

Référence : <https://www.waveshare.com/wiki/ESP32-C6-LCD-1.47>.

## Cible supplémentaire : JC4832W535 / JC3248W535EN

Le profil expérimental `s3lcd/` vise la carte ESP32-S3 de cette
[fiche produit AliExpress](https://fr.aliexpress.com/item/1005008497304058.html),
référencée sur certaines documentations communautaires comme **JC3248W535EN**.
L'écran AXS15231B 320×480 est en QSPI ; le tactile capacitif partage la puce
AXS15231B et utilise I²C. Ce n'est **pas** un écran SPI ST7789 et il ne peut pas
utiliser le firmware C6.

| Fonction | GPIO / valeur |
|---|---|
| Écran QSPI CS / SCK | 45 / 47 |
| Écran QSPI DATA0..3 | 21 / 48 / 40 / 39 |
| Rétroéclairage | GPIO1, PWM |
| Tactile I²C SDA / SCL | 4 / 8 |
| Tactile I²C | adresse `0x3B` |
| Bouton BOOT | GPIO0, actif bas |

Ces brochages proviennent du port communautaire JC3248W535EN ; vérifier que la
variante physique correspond bien à cette famille avant de flasher. Le profil
S3 n'active ni lecteur microSD ni LED RVB (aucun de ces périphériques n'est
confirmé sur la carte de cette annonce). Il affiche le robot intégré et peut
lire des packs copiés dans la flash avec `python -m pc.pet install ...
--storage flash`.

### Firmware MicroPython requis

Le firmware MicroPython générique `ESP32_GENERIC_S3` ne contient pas le pilote
QSPI AXS15231B. Le profil utilise le firmware précompilé communautaire
[MicroPython/LVGL JC3248W535](https://github.com/de-dh/ESP32-JC3248W535-Micropython-LVGL),
avec les modules natifs `lcd_bus`, `lvgl` et `display_driver_framework` et le
pilote fourni dans `s3lcd/vendor/`. Cette version a été testée sur la carte
JC4832W535 : REPL USB, écran et réponse USB OpenBuddy fonctionnent.

Une fois ce firmware installé, `python -m pc.deploy --board s3 --port COMx`
copie uniquement les fichiers Python OpenBuddy sans effacer la flash. Le script
ne compile ni ne flashe MicroPython. Pour les animations :
`python -m pc.pet install build/pets/super-saiyan-goku-combat --storage flash
--port COMx`. La sélection du pet et ses images résident alors dans le système
de fichiers interne, pas sur une microSD. Un toucher dans la moitié droite passe au
pet flash suivant ; un toucher dans la moitié gauche ramène Visual Studio Code au
premier plan, quel que soit l'état OpenCode. Aucune action tactile
n'approuve des permissions ou formulaires OpenCode. L'écran et l'USB ont été vérifiés ;
le BLE reste à valider sur matériel. Le framebuffer LVGL
utilise 307 200 octets en RAM PSRAM ; les images RGB565-BE sont converties avant
affichage. L'interface est en paysage 480 × 320.
