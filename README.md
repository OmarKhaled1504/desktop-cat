# Desktop Cat

A little cat that lives on your Windows desktop. It wanders around the screen, runs, leaps, plays, stretches,
chases your mouse and naps on the taskbar. It stays on top of your other windows but never takes the keyboard
focus, and clicks beside the cat go to whatever is underneath.

![The cat's animations](assets/spritesheet.webp)

## Run it

You need Windows 10 or 11 and [Python 3.11 or newer](https://www.python.org/downloads/).

```
git clone https://github.com/OmarKhaled1504/desktop-cat.git
cd desktop-cat
python -m pip install -r requirements.txt
pythonw desktop_cat.pyw
```

If nothing appears, check that you are in the `desktop-cat` folder: `pythonw` shows no error when it cannot find
the file. Running `python desktop_cat.pyw` instead shows what went wrong.

After the first time you can also just double-click `desktop_cat.pyw`. To have the cat there every time you sign
in, press Win+R, open `shell:startup`, and put a shortcut to `desktop_cat.pyw` in that folder.

## Make a portable .exe

To get one `DesktopCat.exe` that runs on any Windows 10 or 11 PC without Python, run this once in the
`desktop-cat` folder (it needs Python itself):

```
powershell -ExecutionPolicy Bypass -File build.ps1
```

The file appears in `dist\DesktopCat.exe`. Copy it anywhere and double-click it. It is not signed, so Windows
SmartScreen may warn about it (**More info**, then **Run anyway**), and PCs with Smart App Control turned on
refuse to run it at all.

## Living with it

| Do this | The cat |
| --- | --- |
| Click it | enjoys the petting, swats back, or jumps in fright |
| Click it while it sleeps | wakes up and stretches |
| Whizz the mouse past it while it sits | may chase the cursor and pounce |
| Right-click it | offers **Sleep on the taskbar** (until you click it) and **Exit** |

After a chase it leaves the mouse alone for a while, and it stops beside the cursor, not on top of it.
It lives on your main monitor only.

## How it works

| File | Job |
| --- | --- |
| `cat.py` | What the cat does and how it moves. Knows nothing about Windows, so it can be tested at high speed. |
| `overlay.py` | A see-through, always-on-top picture on the desktop. Knows nothing about cats. |
| `desktop_cat.pyw` | Draws the one on the other. |
| `tools/extract_frames.py` | Cuts `assets/spritesheet.webp` into the aligned frames in `assets/cat.png`. |

To change the cat's habits, edit the chances in `_next_activity` in `cat.py`. To use another sprite sheet with the
same rows, replace `assets/spritesheet.webp` and run `python tools/extract_frames.py`.

Run the tests with `python -m unittest discover tests`.

## License

[MIT](LICENSE)
