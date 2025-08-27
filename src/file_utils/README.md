# normalize_tree.py

A Python utility to **recursively normalize file and folder names** into a safe and consistent format.  
It is useful when working with shared repositories, robotics projects, or any workflow where predictable filenames matter.

---

## ✨ Features
- Renames **both files and directories** (not the root itself).
- Converts names to **ASCII only** with a **custom transliteration map**:
  - `ß → ss`, `ä → ae`, `ö → oe`, `ü → ue`, `æ → ae`, `œ → oe`, `ñ → n`, `ç → c`, etc.
- Supports two **naming styles**:
  - `snake` (default): `example_file.pdf`
  - `title`: `Example_File.pdf`
- Replaces spaces and symbols with underscores, collapses multiple underscores.
- Keeps **file extensions lowercase**.
- Avoids collisions by appending `_1`, `_2`, …
- Includes filters for **file extensions** (default: `.pdf`, but you can add more).
- Hidden files and folders (`.git`, `.cache`, etc.) are skipped by default, but can be included.
- **Actually renames by default** — use `--dry-run` to preview.

---

## 📦 Requirements
- Python 3.8+  
- No third-party dependencies (only standard library).

---

## 🚀 Usage

### Basic
```bash
# Rename PDFs (default) under current directory
python normalize_tree.py .
```

### Preview changes
```bash
python normalize_tree.py . --dry-run
```

### Include other extensions
```bash
python normalize_tree.py /path/to/root --ext pdf --ext docx,jpg,png
```

### Change style
```bash
# snake_case (default): example_file.pdf
python normalize_tree.py . --style snake

# Title_Case: Example_File.pdf
python normalize_tree.py . --style title
```

### Include hidden files and folders
```bash
python normalize_tree.py . --include-hidden
```

---

## 🔧 Options

| Option | Description | Default |
|--------|-------------|---------|
| `root` | Root directory to scan (the root itself is not renamed). | Required |
| `--ext`, `-e` | File extensions to include. Can repeat or use comma lists. | `pdf` |
| `--style` | Naming style: `snake` → `example_file.pdf`, `title` → `Example_File.pdf`. | `snake` |
| `--dry-run` | Show planned renames but don’t apply. | Off |
| `--include-hidden` | Process hidden files/folders (starting with `.`). | Off |

---

## 📖 Examples

Before:
```
./My Folder/Über file 01.PDF
./My Folder/Notes&Refs.DOCX
./.hidden/Äccent+Symbols.pdf
```

Run:
```bash
python normalize_tree.py . --ext pdf,docx --style snake
```

After:
```
./my_folder/ueber_file_01.pdf
./my_folder/notes_and_refs.docx
./.hidden/accent_symbols.pdf
```

---

## ⚖️ Why snake_case?

- Lowercase avoids issues on case-insensitive filesystems (Windows/macOS).
- Easier to handle in Git, shell scripts, and ROS projects.
- No quoting/escaping required in terminals.

If you prefer capitalized words, use `--style title` to get `Example_File.pdf`.

---

