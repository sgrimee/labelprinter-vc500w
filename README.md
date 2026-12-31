# Brother VC-500W Label Printer Control

Python CLI tools for controlling the [Brother VC-500W](https://www.brother-usa.com/products/vc500w) label printer from Linux, macOS, and other Unix-like systems.

**Features:**
- 🖨️ Print text labels with automatic image generation
- 🎨 Send custom JPEG images to printer
- 📊 Check printer status and tape remaining
- ⚙️ Configure via JSON config file
- 🔧 Horizontal and vertical text support
- 📬 Optional CUPS queue mode with job management
- 🏷️ gLabels templates for all cassette widths — see [contrib/glabels](contrib/glabels/README.md)
- 🖨️ CUPS backend: print from any app (gLabels, LibreOffice, …) in vivid mode with cut modes — see [contrib/cups](contrib/cups/README.md)
- 🚀 Easy installation with `uv tool` or Nix

Fork from [m7i.org/projects/labelprinter-linux-python-for-vc-500w](https://m7i.org/projects/labelprinter-linux-python-for-vc-500w/)

**License:** AGPLv3 (see LICENSE file)

## Disclaimer

This is an unofficial, open-source package with no warranty or support guarantees. Use at your own risk. The authors are not responsible for any damage to your printer or system.

---

## Installation

### Option 1: uv tool (Recommended)

Fast, isolated installation using [uv](https://github.com/astral-sh/uv):

```bash
# Install from local directory
uv tool install /path/to/labelprinter-vc500w

# Or install from git
uv tool install git+https://github.com/sgrimee/labelprinter-vc500w

# Commands now available system-wide:
label-text "Hello World"
label-raw --host 192.168.1.100 --print-jpeg image.jpg
```

**Update after changes:**
```bash
uv tool install --force /path/to/labelprinter-vc500w
```

### Option 2: Nix Flakes

#### Install to user profile:
```bash
nix profile install github:sgrimee/labelprinter-vc500w
# Or from local directory:
nix profile install .
```

#### Run without installing:
```bash
nix run github:sgrimee/labelprinter-vc500w -- "Hello World"
```

#### Add to NixOS configuration:
```nix
{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    labelprinter.url = "github:sgrimee/labelprinter-vc500w";
  };

  outputs = { nixpkgs, labelprinter, ... }: {
    nixosConfigurations.yourhostname = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        {
          environment.systemPackages = [
            labelprinter.packages.x86_64-linux.default
          ];
        }
      ];
    };
  };
}
```

#### Add to Home Manager:
```nix
{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    home-manager.url = "github:nix-community/home-manager";
    labelprinter.url = "github:yourusername/labelprinter-vc500w";
  };

  outputs = { nixpkgs, home-manager, labelprinter, ... }: {
    homeConfigurations.yourusername = home-manager.lib.homeManagerConfiguration {
      pkgs = nixpkgs.legacyPackages.x86_64-linux;
      modules = [
        {
          home.packages = [
            labelprinter.packages.x86_64-linux.default
          ];
        }
      ];
    };
  };
}
```

#### Add to macOS with nix-darwin:
```nix
{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    darwin.url = "github:lnl7/nix-darwin";
    labelprinter.url = "github:sgrimee/labelprinter-vc500w";
  };

  outputs = { nixpkgs, darwin, labelprinter, ... }: {
    darwinConfigurations.yourhostname = darwin.lib.darwinSystem {
      system = "aarch64-darwin";  # or x86_64-darwin
      modules = [
        {
          environment.systemPackages = [
            labelprinter.packages.aarch64-darwin.default
          ];
        }
      ];
    };
  };
}
```

### Option 3: pip/pipx

```bash
# With pipx (isolated environment)
pipx install /path/to/labelprinter-vc500w

# Or with pip
pip install /path/to/labelprinter-vc500w
```

---

## Quick Start

### 1. Find your printer's IP address

```bash
# Option A: Use the included script
mise run printer-ip

# Option B: Use nbtscan
nbtscan -v -s : 192.168.1.1/24 | grep "VC-500W"

# Option C: Check your router's DHCP leases
# Look for device named "VC-500W####"
```

### 2. Configure the printer

```bash
# Run the setup script to auto-detect and save printer hostname
mise run setup-printer

# Or manually edit ~/.config/labelprinter/config.json
```

Configuration file location: `~/.config/labelprinter/config.json`

Example config:
```json
{
  "host": "VC-500W4188.local",
  "label_width_mm": 25,
  "font_size": 104,
  "font": "/path/to/font.ttf",
  "pixels_per_mm": 12.48,
  "rotate": 0
}
```

### 3. Print a label!

```bash
# Simple text label
label-text "Hello World"

# With options
label-text "My Label" --host VC-500W.local --width 25 --font-size 100

# Preview without printing
label-text "Test" --dry-run --preview

# Vertical text
label-text "Vertical" --rotate 90
```

---

## Configuration File

Configuration is stored in: `~/.config/labelprinter/config.json`

The file is created automatically on first run. You can edit it manually or use `mise run setup-printer` for auto-configuration.

### Complete Configuration Example

```json
{
  "host": "VC-500W4188.local",
  "label_width_mm": 25,
  "font_size": 104,
  "font": "/path/to/font.ttf",
  "padding": 50,
  "rotate": 0,
  "pixels_per_mm": 12.48,
  "text_padding_pixels": 0,
  "print_timeout": 120,
  "avahi_timeout": 10,
  "cups": {
    "enabled": false,
    "queue_name": "BrotherVC500W",
    "auto_process": false
  }
}
```

### Configuration Parameters

**Printer Settings:**
- `host` - Printer hostname or IP address (e.g., "VC-500W4188.local" or "192.168.1.100") — also the default for `label-raw --host`
- `label_width_mm` - Tape width in millimeters (12, 19, 25, 29, 38, 50)

**Font Settings:**
- `font_size` - Font size in points (80-150 typical; use ~104 for 25mm tape)
- `font` - Path to TrueType font file (or system font name)
- `rotate` - Text rotation: 0 (horizontal), 90, 180, or 270 degrees

**Image Generation:**
- `pixels_per_mm` - Printer resolution (12.48 for VC-500W, ~317 DPI - don't change)
- `padding` - Image padding in pixels (deprecated, use text_padding_pixels)
- `text_padding_pixels` - Extra padding around text (0 for minimal waste)

**Timeouts:**
- `print_timeout` - Maximum seconds to wait for printing (default: 120); also the default for `label-raw --timeout`
- `avahi_timeout` - Seconds to wait for mDNS resolution (default: 10)

**CUPS Queue Mode (Optional):**
- `cups.enabled` - Set to `true` to enable queue mode, `false` for direct printing (default: false)
- `cups.queue_name` - Name of CUPS printer queue (default: "BrotherVC500W")
- `cups.auto_process` - Reserved for future use (default: false)

### Recommended Font Sizes by Tape Width

| Tape Width | Recommended Font Size | Notes |
|------------|----------------------|-------|
| 12mm | 40-60 | Small labels |
| 19mm | 70-90 | Medium labels |
| 25mm | 90-120 | Standard labels (104 works well) |
| 29mm | 100-130 | Large labels |
| 38mm | 120-160 | Extra large |
| 50mm | 150-200 | Maximum size |

**Tip:** Run `label-text` without `--no-auto-detect` to let it automatically detect tape width and suggest optimal font size.

---

## Printing Modes

Both `label-text` and `label-raw` support two printing modes:

### 1. Direct Mode (Default)

**How it works**: Sends print jobs directly to the printer via TCP/IP socket connection
**Speed**: Immediate (blocks until printer is ready and completes printing)
**Best for**: Single labels, quick testing, simple scripts
**Example**: `label-raw --host VC-500W.local --print-jpeg image.jpg`

**Characteristics:**
- Synchronous operation - waits for print completion
- No dependencies beyond Python and Pillow
- Simple, straightforward printing
- Immediate feedback on success or failure

### 2. Queue Mode (Optional - Requires CUPS)

**How it works**: Jobs are submitted to a CUPS queue and processed by a background daemon
**Speed**: Fire-and-forget (returns immediately, prints later)
**Best for**: Multiple labels, batch printing, busy printers
**Setup**: Run `label-queue-setup` to configure
**Example**: `label-raw --host VC-500W.local --print-jpeg image.jpg --queue`

**Characteristics:**
- Asynchronous operation - submit and continue working
- Automatic retry when printer is busy
- Job persistence across system reboots
- Requires CUPS and pycups library

### Mode Selection

**Both commands are config-aware** and automatically use the mode specified in `~/.config/labelprinter/config.json`:

```json
{
  "cups": {
    "enabled": false  // false = direct mode (default), true = queue mode
  }
}
```

**Override with flags:**
- `--direct` - Force direct mode for this print (ignore config)
- `--queue` - Force queue mode for this print (ignore config)

**Examples:**
```bash
# Use mode from config (default behavior)
label-text "Hello World"
label-raw --host VC-500W.local --print-jpeg image.jpg

# Force direct mode (even if CUPS is enabled in config)
label-text "Urgent Label" --direct
label-raw --host VC-500W.local --print-jpeg image.jpg --direct

# Force queue mode (even if CUPS is disabled in config)
label-text "Batch Job" --queue
label-raw --host VC-500W.local --print-jpeg image.jpg --queue
```

---

## Usage

### Text Printing (`label-text`)

The main command for printing text labels:

```bash
label-text "Your Text Here" [options]
```

**Options:**
- `--host HOST` - Override printer IP/hostname from config
- `--width WIDTH` - Label width in mm (default: 25)
- `--font-size SIZE` - Font size in points (default: 104)
- `--rotate DEGREES` - Rotate text: 0, 90, 180, or 270
- `--dry-run` - Create image but don't print
- `--preview` - Show preview in terminal (requires chafa/catimg/tiv)
- `--debug` - Show detailed debug output
- `--no-auto-detect` - Skip auto-detection of tape width from printer
- `--direct` - Force direct printing mode (ignore CUPS config)
- `--queue` - Force queue mode via CUPS (ignore config)

**Auto-Detection:**
By default, `label-text` automatically queries the printer to detect the installed tape width. If the detected width differs from your config file, it will:
- Use the detected width for printing
- Show a warning about the mismatch
- Suggest an appropriate font size if needed

Use `--width` to explicitly override, or `--no-auto-detect` to skip detection and use config values.

**Examples:**
```bash
# Basic usage
label-text "Storage Box A"

# Different tape width
label-text "Narrow Label" --width 12

# Vertical orientation
label-text "Side Label" --rotate 90

# Preview before printing
label-text "Test Label" --dry-run --preview

# Custom printer and size
label-text "Custom" --host 192.168.1.100 --font-size 80
```

### Raw Image Printing (`label-raw`)

Send JPEG images to the printer (respects CUPS config, or use `--direct`/`--queue` to override):

```bash
label-raw --host HOST --print-jpeg IMAGE.jpg [options]
```

**Options:**
- `-h HOST, --host HOST` - Printer IP/hostname (required)
- `-p PORT, --port PORT` - Printer port (default: 9100)
- `--print-mode {vivid,normal}` - Print quality (default: vivid)
- `--print-cut {none,half,full}` - Cut mode (default: full)
- `--wait-after-print` - Wait for printer to finish before returning
- `--get-status` - Check printer status
- `--release JOB_ID` - Release stuck print job
- `-j, --json` - Output status in JSON format
- `--direct` - Force direct printing mode (ignore CUPS config)
- `--queue` - Force queue mode via CUPS (ignore config)

**Examples:**
```bash
# Print an image (uses config mode or default direct)
label-raw --host VC-500W.local --print-jpeg label.jpg

# Force direct mode (bypass CUPS even if enabled)
label-raw --host VC-500W.local --print-jpeg label.jpg --direct

# Force queue mode
label-raw --host VC-500W.local --print-jpeg label.jpg --queue

# Check printer status
label-raw --host VC-500W.local --get-status

# Get status as JSON
label-raw --host VC-500W.local --get-status --json

# Print with custom settings
label-raw --host VC-500W.local --print-jpeg image.jpg \
  --print-mode normal --print-cut half
```

---

## CUPS Queue Management (Optional)

For scenarios where the printer may be busy or you want to batch print jobs, you can enable CUPS queue mode. This allows jobs to be queued and processed when the printer is available, preventing lost print requests.

### Why Use CUPS Queue Mode?

**Problem**: When the CLI blocks waiting for the printer and fails because the printer is busy, the print request is lost.

**Solution**: CUPS queue mode provides:
- **Fire-and-forget printing**: Commands return immediately after queuing
- **Automatic retry**: Jobs wait in queue until printer is available
- **Job management**: View, cancel, and manage pending print jobs
- **Standard interface**: Uses CUPS, the standard printing system on Unix/Linux

### Setup

1. **Install CUPS** (if not already installed):
   ```bash
   # Debian/Ubuntu
   sudo apt install cups

   # Fedora/RHEL
   sudo dnf install cups

   # Arch Linux
   sudo pacman -S cups

   # macOS - CUPS is pre-installed
   ```

2. **Install with CUPS support**:
   ```bash
   # With uv tool
   uv tool install --with pycups /path/to/labelprinter-vc500w
   # Or if already installed
   uv tool install --force --with pycups /path/to/labelprinter-vc500w

   # With pip
   pip install pycups
   ```

   **Note**: `pycups` requires a C compiler and CUPS development libraries. On some systems you may need:
   ```bash
   # Debian/Ubuntu
   sudo apt install libcups2-dev gcc python3-dev

   # Fedora/RHEL
   sudo dnf install cups-devel gcc python3-devel
   ```

3. **Configure CUPS queue**:
   ```bash
   label-queue-setup
   ```

   This will:
   - Create a CUPS printer queue named "BrotherVC500W"
   - Configure it to hold jobs (not auto-print)
   - Update your labelprinter config to enable CUPS mode

4. **Verify setup**:
   ```bash
   label-queue-setup --check
   ```

### Usage

Once CUPS mode is enabled, `label-text` will automatically queue jobs instead of printing directly:

```bash
# Start the worker daemon (in a separate terminal or as background service)
label-queue-worker

# Submit jobs (they'll be processed automatically)
label-text "Label 1"
label-text "Label 2"
label-text "Label 3"

# View pending jobs
label-queue list

# Jobs are processed automatically by the daemon!
```

### Queue Management Commands

**`label-queue list`** - View pending jobs
```bash
label-queue list          # Show pending jobs
label-queue list --all    # Show all jobs (including completed)
```

**`label-queue cancel`** - Cancel jobs
```bash
label-queue cancel 123      # Cancel job 123
label-queue cancel --all    # Cancel all pending jobs
label-queue cancel 123 --purge  # Cancel and delete job data
```

**`label-queue-worker`** - Process queued jobs

By default, the worker runs as a daemon (keeps running and waits for new jobs):

```bash
label-queue-worker                # Daemon mode (keeps running)
label-queue-worker --once         # Process current batch and exit (for cron)
label-queue-worker --dry-run      # Test mode (no actual printing)
label-queue-worker --verbose      # Show detailed output
```

**`label-queue status`** - Show queue status
```bash
label-queue status
```

### Queue Worker Modes

**Daemon Mode (Default):**
- Keeps running and monitors the queue
- Processes jobs immediately as they arrive
- Retries jobs if printer is busy
- Press Ctrl+C to stop

```bash
# Start worker as daemon
label-queue-worker

# With custom polling interval (default: 5s)
label-queue-worker --poll-interval 10

# Show what's happening
label-queue-worker --verbose
```

**One-Shot Mode (--once):**
- Process current batch and exit
- Useful for cron jobs or manual runs
- Exits when queue is empty or all jobs processed

```bash
# Process current jobs and exit
label-queue-worker --once

# For cron: process every 5 minutes
*/5 * * * * label-queue-worker --once
```

### Advanced Options

The queue worker handles printer busy states automatically:

```bash
# Custom retry delay for busy printer (default: 30s)
label-queue-worker --retry-delay 60

# Test mode without printing
label-queue-worker --dry-run
```

### Disabling CUPS Mode

To return to direct printing mode:

```bash
label-queue-setup --remove
```

This will:
- Remove the CUPS printer queue
- Disable CUPS mode in your config
- Return `label-text` to direct printing behavior

### How It Works

When CUPS mode is enabled:

1. **`label-text`** creates the label image and submits it to the CUPS queue (fire-and-forget)
2. Jobs remain in "held" state in CUPS
3. **`label-queue-worker`** processes held jobs:
   - Reads jobs from CUPS queue
   - Sends them to the printer using existing `label-raw` logic
   - Handles "printer busy" errors with automatic retry
   - Marks jobs as completed or failed
4. **`label-queue`** provides job management (list, cancel, status)

This hybrid approach gives you CUPS benefits (standard queue interface, job persistence) while using your custom printer protocol for actual printing.

---

## Development

### Using mise

The project includes a `mise.toml` that pins Python/uv and defines common tasks:

```bash
# Show all available tasks
mise tasks

# Get printer IP address
mise run printer-ip

# Setup printer configuration
mise run setup-printer

# Print text label (direct, no queue)
mise run print-text-direct "Your Text"

# Preview label without printing
mise run preview-text "Your Text"

# Install dependencies
mise run sync

# Install the CLI system-wide
mise run install
```

### Using Nix development shell

```bash
# Enter development environment
nix develop

# Or use direnv
echo "use flake" > .envrc
direnv allow
```

The dev shell includes:
- Python 3 with Pillow
- uv for package management
- mise for task running
- chafa for terminal image preview
- ruff, mypy, pytest for code quality (installed by `uv sync`)

### Running tests

```bash
# Run all tests
pytest labelprinter/test/

# Run specific test
pytest labelprinter/test/test_printer.py::TestPrinter::test_method_name

# Test printer connection
mise run test-printer
```

### Code style

The project follows these conventions:
- Linting and autofixes: `ruff` (`mise run format`)
- Type checking: `mypy` (`mise run type-check`)
- Import style: standard lib, then third-party, then local
- Naming: PascalCase for classes, snake_case for functions/variables

See `AGENTS.md` for detailed coding guidelines.

---

## Label Image Generation

For horizontal text labels, the image generation follows these requirements:

1. **Image HEIGHT = Full label width** (312px for 25mm tape)
   - Prevents printer auto-scaling that enlarges text
   - Height must equal `label_width_mm * pixels_per_mm`

2. **Image WIDTH = Text width + padding**
   - Left padding: ~2 characters before text
   - Right padding: ~2 characters after text
   - Minimizes label waste while providing clean margins

3. **Text height ≈ 1/3 of label width** (~104px for 25mm)
   - Vertically centered with white space above/below
   - Adjust `font_size` in config (typically ~104 for 25mm tape)

**Example for 25mm tape:**
- Label width: 25mm = 312 pixels
- Image: 735×312 pixels (width varies with text)
- Text height: ~76-104 pixels (24-33% of label)
- Font size: ~104pt
- Left/right padding: ~124px each (~2 characters)

See `AGENTS.md` for complete image generation requirements.

---

## Troubleshooting

### Printer not found
- Check printer is on and connected to network
- Verify IP address: `mise run printer-ip`
- Try printer hostname: `VC-500W####.local` (check printer display)
- Check firewall allows port 9100

### Print job stuck
```bash
# Release stuck job
label-raw --host VC-500W.local --release JOB_ID

# Check printer status
label-raw --host VC-500W.local --get-status
```

### Text too large/small
- Adjust `font_size` in config: `~/.config/labelprinter/config.json`
- Or use `--font-size` option: `label-text "Text" --font-size 80`
- For 25mm tape: font size 80-120 works well
- For 12mm tape: try font size 40-60

### Image creation fails
- Ensure Pillow is installed: `pip install Pillow`
- Check font path in config file
- Try with default font (auto-selected if config font missing)

### Command not found
- Check `~/.local/bin` is in PATH
- For uv: `export PATH="$HOME/.local/bin:$PATH"`
- For Nix: Commands should be in PATH automatically

---

## Architecture Overview

```
labelprinter/
├── __init__.py
├── __main__.py          # label-raw: Raw printer control (config-aware)
├── connection.py        # TCP/IP connection handling
├── printer.py           # Printer protocol implementation
├── print_text.py        # label-text: Text-to-label main CLI (config-aware)
├── queue_worker.py      # label-queue-worker: CUPS job processor
├── queue_manager.py     # label-queue: CUPS job management
├── queue_setup.py       # label-queue-setup: CUPS configuration
└── test/
    └── test_printer.py  # Unit tests

Configuration: ~/.config/labelprinter/config.json
Generated images: ./images/ (when using label-text)
```

**Commands:**

**Main Commands (Config-Aware):**
- `label-text` - High-level: converts text to JPEG and prints (respects CUPS config)
- `label-raw` - Low-level: sends JPEG images to printer (respects CUPS config)
  - Both support `--direct` and `--queue` flags to override config

**Queue Management (CUPS):**
- `label-queue-worker` - Background daemon: processes queued jobs using `label-raw`
- `label-queue` - Queue management: list, cancel, status
- `label-queue-setup` - One-time setup: configure CUPS queue

---

## Contributing

Contributions welcome! Please:
1. Follow the code style guidelines in `AGENTS.md`
2. Add tests for new features
3. Update documentation
4. Test with actual hardware if possible

---

## Credits

- Original implementation: [Andrea Micheloni](https://m7i.org/projects/labelprinter-linux-python-for-vc-500w/)
- This fork: Enhanced with text printing, Nix packaging, and modern tooling

---

## Related Projects

- [brother_ql](https://github.com/pklaus/brother_ql) - For QL-series label printers

---

## License

AGPLv3 - See LICENSE file for details.

This program comes with ABSOLUTELY NO WARRANTY. This is free software, and you are welcome to redistribute it under certain conditions. See the GNU Affero General Public License for more details.
