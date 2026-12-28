# Commands and behavior

The local assistant can answer ordinary questions, reason about source code, perform supported model tool calls, and execute a small set of direct user instructions. Use the model picker for locally installed models. The cloud picker is absent until an authorized route is configured; each desktop cloud request has a confirmation dialog.

| Example | Real effect |
|---|---|
| `open calculator` | Launch configured macOS app |
| `open portfolio website` | Open explicitly configured URL |
| `SOX git status` | Read recent commits and working-tree status |
| `project overview` | Read each configured repository |
| `find README in sox` | Search allowed source filenames |
| `read sox file README.md` | Read bounded source text |
| `what should I study today` | Create a simple recommendation from local recorded tests and unfinished packets |
| `when is my next JEE test?` | List future recorded tests |
| `calculate (7*9)+2` | Use strict arithmetic parser |
| `remember that …` | Store an explicit local fact |
| `show memory` | List saved facts |
| `add task review chapter 5` | Save a personal task locally |
| `show tasks` | List tasks and completion status |
| `complete task ID` | Mark an existing task done |
| `task history` | List recent reasoning runs |
| `system status` | Report available model service, storage and battery status |

Preferences in the application menu let you set a writing style and dry-humour level. Voice replies are local macOS speech. Dictation records only after explicit interaction; wake-word mode must be enabled deliberately. Stop interrupts the assistant's request process and disables listening. It cannot guarantee that a previously submitted remote compute request is cancelled by a remote provider.

The model can read only configured files and selected data. It cannot execute arbitrary commands, install software, bypass safety controls, edit external records, purchase services, grant permissions, or make changes to repositories.
