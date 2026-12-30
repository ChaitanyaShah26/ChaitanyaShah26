# Profile guide

This is the personal guide for this repository. The page on your GitHub profile is a set of drawings. You change the words in `profile.toml`. A small Python program draws the pictures into `assets/` and writes `README.md`.

Nothing needs installing except Python 3.11 or newer, for working on your own computer. GitHub runs the same program for you.

## What each file is for

| File or folder | What it is | Do you edit it? |
| --- | --- | --- |
| `profile.toml` | Name, about, links, projects, logos to enlarge, trophies, view counter | Yes. This is the file you change |
| `README.md` | What GitHub shows on your profile | Only the notes above or below the `AUTO` marks. The marks themselves are rewritten |
| `TROPHIES.md` | The tier table | No. It is rewritten from `profile.toml` |
| `assets/` | The drawings, dark and light | No |
| `generator/logos.json` | Every tech logo | Only to remove a logo, or to change its name or group |
| `generator/new-logos/` | Drop a new SVG here | Yes, when adding a logo |
| `generator/data.json` | The latest GitHub numbers | No |
| `generator/` | The program that draws the page | Only if you want to change the look |
| `docs/GUIDE.md` | This guide | Yes, if you want your own notes |
| `.github/workflows/update-profile.yml` | The GitHub Action that refreshes the page | Only if you change how updates run |
| `preview.html` | A local preview. Never uploaded | No. It is rebuilt when you ask |

## Change the page

1. Edit `profile.toml`.
2. On your computer, redraw and look:

```
python generator/render.py
python generator/tools/preview.py
```

Open `preview.html`. It has buttons for dark, light, desktop and phone.

3. When it looks right, commit and push to `main`. The Action redraws the page about a minute later. It also redraws every six hours, so the numbers stay current even if you change nothing.

If `profile.toml` has a mistake, the program says what is wrong and leaves the page as it was.

### What lives in `profile.toml`

| To change | Where |
| --- | --- |
| Name, headline, title, location, fields | The top of the file |
| About | `about`. Put `**` around words that should stand out. Leave an empty line between paragraphs |
| Portfolio, resume and other links | Each `[[links]]` block. One to five |
| A project | Each `[[projects]]` block |
| Which logos are drawn larger | `[stack] large` |
| A different scatter of the logos | `[stack] shuffle`. Any other whole number |
| The view count | `[views]`. `"komarev"`, `"own"`, or `"off"` |
| Trophies | Each `[[trophies]]` block |

A link `icon` can be `globe`, `file`, `linkedin`, `mail`, `instagram`, `link`, or any logo id.

### Add a project

Copy a project block, paste it where you want it, and change the words.

```toml
[[projects]]
name = "My project"
kind = "Web app"
text = "One sentence on what it does and for whom"
live = "https://example.com"
code = "https://github.com/ChaitanyaShah26/my-project"
tools = ["python", "react"]
color = "green"
icon = "diagram"
```

- `name`, `text`, and one of `live` or `code` are required. The card opens `live` when there is one.
- `small = true` makes a compact card. Those go two to a row, after the large cards.
- `color` is `cyan`, `violet`, `rose`, `green`, `amber`, `orange` or `blue`.
- `icon` is the drawing: `diagram`, `agents`, `document`, `chart`, or any icon name in `generator/art.py`.
- `tools` are logo ids. List them with `python generator/logos.py list`.

The card picks its side of the line by itself. You can add, remove or reorder projects freely.

### Hide something for a while

Comment the lines out with `#`, or delete the block. The text stays in the file if you comment it, so you can put it back.

- **One project, link or trophy:** comment out that block.
- **Every project:** comment out every `[[projects]]` block. The Projects heading goes with them.
- **Every trophy:** comment out every `[[trophies]]` block. The GitHub card then ends after the 3D graph.
- **The view count:** set `use = "off"` under `[views]`.

The tech stack and the GitHub stats card always appear. The name, about and at least one link are required.

Then redraw, or push to `main`.

## README.md

Open `README.md` and you will see one labelled line for each strip: Top, each link, each project, Tech stack, GitHub. The labels are comments. GitHub does not show them, and they keep the strips joined so no gap appears between the pictures.

The next `python generator/render.py` replaces everything between `<!-- AUTO:page -->` and `<!-- /AUTO:page -->`. A change you type inside that block is lost. Change the page in `profile.toml`.

You can write your own text above the first `AUTO` mark or below the last one. The generator leaves it alone. If that text is not inside a comment, it shows on the profile.

## Logos

Every logo in `generator/logos.json` appears in the tech stack.

To add one, put a plain SVG in `generator/new-logos/`, named after the tool, for example `Bun.svg`. A subfolder becomes its group: `Backend/Bun.svg`. Then push, or run `python generator/render.py`. The logo gets the same tile as the others and the file you dropped is removed.

- To choose the name or the tile: `python generator/logos.py add bun.svg --name "Bun" --plate light`
- To look for a ready-made logo: `python generator/logos.py find bun`, then `python generator/logos.py get bun`
- To remove one: delete its entry from `generator/logos.json`, and take its id out of any project or `large` list

Text inside a logo has to be converted to paths first. In Figma that is Outline stroke or Flatten. In Inkscape it is Object to path.

The two files in `generator/licenses/` are the MIT licences of the logo collections that `find` and `get` can download from. Keep them while those commands stay in the project. The font licences sit next to the fonts, in `generator/fonts/`.

## Numbers

The Action fetches them. To refresh them yourself, in PowerShell, with the GitHub CLI signed in:

```
$env:GITHUB_TOKEN = gh auth token
python generator/fetch.py
python generator/render.py
```

On GitHub you can also open **Actions**, then **Update profile**, then **Run workflow**.

If GitHub cannot be reached, the last good numbers in `generator/data.json` stay.

What the page shows:

- Last 30 days, as contributions per day
- All-time contributions, stars, merged pull requests and followers
- The 3D graph, with the past-year contribution count
- Top languages, with no counts
- Trophies that have reached at least Bronze

Streaks, active days and busiest days are left off the stats card. The longest-streak trophy is separate. To stop showing it, remove its `[[trophies]]` block.

## Profile views

The count comes from komarev.com, the counter this profile has always used. An invisible image counts the visit. The number is drawn at the top of the page. If komarev.com is down, the last number stays.

`generator/counter/` is a replacement you can host yourself. The steps are in `generator/counter/README.md`. After it is running, set `use = "own"` and `own_url` in `profile.toml`.

## The GitHub Action

The workflow is `.github/workflows/update-profile.yml`. It runs:

- when you push to `main` and the change touches `profile.toml`, `README.md`, `generator/` or the workflow itself
- every six hours
- when you press **Run workflow**

It fetches the numbers, redraws the page, runs the tests, and commits only when something changed.

### Let the update commits belong to you

The Action saves its work as a commit authored by you, with GitHub Actions as the committer and as a co-author. Your name and email come from two repository secrets, so they are not written into the workflow file.

Your GitHub account id is `149926880`. With a private email, the address GitHub links to your account is:

```
149926880+ChaitanyaShah26@users.noreply.github.com
```

You can confirm it under **Settings**, then **Emails**, then **Keep my email addresses private**.

1. Open the repository on GitHub.
2. Go to **Settings**, then **Secrets and variables**, then **Actions**.
3. Add **PROFILE_COMMIT_NAME** with the value `Chaitanya Shah`.
4. Add **PROFILE_COMMIT_EMAIL** with the noreply address above, or with another email that is already on your GitHub account.
5. Still in **Settings**, open **Actions**, then **General**. Under **Workflow permissions**, choose **Read and write permissions**, and save.

The email has to be one GitHub already knows for your account. Otherwise the commit will not show your picture, and it will not count as your contribution.

If either secret is missing, the Action stops before it commits and says so. Add the secrets, then run the workflow again.

The Action can only push to `main` after this workflow file is on `main`. Until then, a push to `readme-revamp` does not refresh the live profile.

## Tests

```
python -m unittest discover generator/tests
```

GitHub runs the same tests before it saves an update. If a test fails, nothing is committed.

## Change the look

| File | What it does |
| --- | --- |
| `generator/page.py` | Draws every image. Colours are in `PALETTES` and `COLORS` at the top |
| `generator/readme.py` | Writes the labelled strips into `README.md` |
| `generator/cloud.py` | Scatters the logos |
| `generator/terrain.py` | The contour lines in the background |
| `generator/art.py` | Icons, project drawings and the trophy cup |
| `generator/svg.py` | Drawing, text, the 3D calendar, and the motion in `MOTION` |
| `generator/stats.py` | Turns GitHub data into the numbers on the page |
| `generator/fetch.py` | Gets the data from GitHub |
| `generator/logos.py` | Adds and restyles logos |
| `generator/render.py` | Checks `profile.toml` and runs the rest |

The page is one drawing, cut into strips only where something has to be a link. The cuts stay invisible because each strip is a multiple of 20 tall, the background continues from one strip to the next, and `README.md` never puts a visible line break between two strips.

## First time this goes live

1. Commit the work on `readme-revamp` and push that branch.
2. Add the two secrets and allow the workflow to write, as above.
3. Merge `readme-revamp` into `main` when you are happy with the page.
4. Open **Actions**, run **Update profile** once, and check the live profile.
