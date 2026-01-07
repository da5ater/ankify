# Ankify (Obsidian Anki Exporter)

**Ankify** is a powerful CLI tool that automates the creation of Anki flashcards from your Obsidian notes using Google's Gemini. It opens your Gemini Gem in a real browser (preserving your session and context), submits your notes, and extracts the generated flashcards into Anki-ready TSV files.

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.10+** installed on your system.
- A **Google Gemini** account (free).
- A **[Custom Gemini Gem](docs/GEM_SETUP.md)** configured as the "Anki Compiler".  
  *(See the [setup guide](docs/GEM_SETUP.md) for the required Instructions and Knowledge Bank files)*.

### 2. Installation
Clone the repository and run the setup script:

```bash
git clone https://github.com/da5ater/ankify.git
cd ankify
./setup.sh
```

This script will:
- Create a Python virtual environment (`.venv`).
- Install all necessary dependencies.
- Install the Chromium browser required for automation.

### 3. Configuration
Activate the environment and run the interactive configuration wizard:

```bash
source .venv/bin/activate
obsidian-anki-exporter config --init
```

You will be asked to provide:
1.  **Gemini Gem URL**: The URL of your specific Gemini Gem (e.g., `https://gemini.google.com/app/gem_id`).
2.  **Obsidian Vault Name**: The name of your vault (used for generating `obsidian://` links).
3.  **Obsidian Vault Path**: The absolute path to your vault on your computer.

### 4. Usage

The workflow involves two steps:

**Step 1: Launch the Browser**
Start the automation browser. 

> [!IMPORTANT]
> **Before running this command, you MUST close ALL existing instances of Chrome or Chromium (Shroom/Shroomium) on your system.** If any other browser windows are open, the automation will fail to connect.
>
> You must use **Chromium (Shroomium)** for this tool.

```bash
obsidian-anki-exporter launch-browser
```

> **Note:** Keep this terminal window open. The browser acts as the "server" for the exporter. Ensure you are **logged in to Google** in the window that opens.

**Step 2: Export Notes**
In a **new terminal window** (don't forget to `source .venv/bin/activate`), run the export command:

```bash
obsidian-anki-exporter export /path/to/your/note.md
```

Or export an entire folder:
```bash
obsidian-anki-exporter export /path/to/your/folder
```

### Features
- **Dynamic File Naming**: Output files are automatically named after your input folder/file (e.g., `folder_name.tsv`).
- **Configurable Output**: Files are saved to your configured output directory (Default: `/mnt/storage/obsidian/ankiVault`).
- **Batch Processing**: Handles single files or recursively scans directories for all `.md` files.
- **Smart Context**: Uses your custom Gemini Gem system instructions for consistent card generation.

## 🛠 Advanced Usage

- **Custom Output File**:
  ```bash
  obsidian-anki-exporter export my_note.md -o my_custom_cards.tsv
  ```

- **Limit Processed Notes** (for testing):
  ```bash
  obsidian-anki-exporter export my_folder --max 5
  ```

- **Use Existing Chrome Profile**:
  To avoid logging in every time, you can try to use your existing Chrome profile (Linux/macOS):
  ```bash
  obsidian-anki-exporter launch-browser --use-profile
  ```

## 🤝 Contributing
Feel free to open issues or submit PRs to improve the tool!