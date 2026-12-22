## Make your first loop

[Open the Jupiter Loom page](https://jupiter1ne.github.io/memoryos/loom/) · [Hear Neon Hours](https://jupiter1ne.github.io/memoryos/loom/neon-hours.wav)

Choose **JupiterLoom-Beta2-Windows-x64.msi** for a Start menu shortcut or extract **JupiterLoom-Beta2-Portable-x64.zip** and run JupiterLoom.exe. Both Windows builds include Python and four original Jupiter One starter sounds. They are unsigned. Verify downloads with SHA256SUMS.txt.

1. Press **Play beat**. Tap the 16-step grid to change the kick, snare, hats or clap.
2. Open **Guitar Keys**. Tap the onscreen keyboard or connect a guitar interface. Play clean single notes with headphones. Choose electric piano, glass synth or warm organ.
3. Press **Record 4 bars** inside Guitar Keys. **Save loop** exports triggered keys and drums to WAV. **Use take as riff** finds related sounds.
4. Open **Sound Vault** to preview your indexed recordings. Try **Neon Hours** for an original synth-pop demo.

The browser opens locally at http://127.0.0.1:7878/. Close any previous Loom server before launching. Keep the console open while playing.

### Archive and limitations

- Windows builds store recordings in `%LOCALAPPDATA%\Jupiter Loom\Archive`. Source installs keep their separate repository vault. No automatic migration. Back up the archive before upgrading.
- The guitar pedal tracks one pitch at a time. Chords, bends, noisy inputs and device latency can affect detection. Tested with a simulated guitar-range signal. Hardware testing remains welcome.
- Local Qwen coaching requires Lemonade. Online lesson checks are optional. The Visage reference on the web page plays through YouTube. No Visage recording is bundled.
- Source users need Python 3.11+ and NumPy. Run `python -B apps/jupiter_loom.py` from the repository root.

[Quick start](https://github.com/jupiter1ne/memoryos/blob/loom-v0.1.0-beta.2/apps/loom-quickstart.txt)
