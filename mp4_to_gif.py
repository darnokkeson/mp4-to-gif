#!/usr/bin/env python3
"""
Convert MP4 to high-quality GIF with in/out points and custom FPS.
Uses FFmpeg's two-pass palette method for optimal color fidelity.
"""

import subprocess
import os
import sys
import argparse
import tempfile
import shutil


def check_ffmpeg():
    """Verify ffmpeg is installed and accessible."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        print("❌ Error: ffmpeg is not installed or not in PATH.", file=sys.stderr)
        print("🔗 Install: https://ffmpeg.org/download.html", file=sys.stderr)
        sys.exit(1)


def create_high_quality_gif(input_video, output_gif, start_time, end_time, fps=24, scale=None):
    """
    Convert a video segment to a high-quality GIF.
    
    Args:
        input_video (str): Path to source MP4
        output_gif (str): Path for output GIF
        start_time (str): In-point (e.g., "5.0" or "00:00:05.000")
        end_time (str): Out-point (e.g., "8.0" or "00:00:08.000")
        fps (int): Target frames per second
        scale (str, optional): Resize filter (e.g., "320:-1" for 320px width)
    """
    if not os.path.isfile(input_video):
        raise FileNotFoundError(f"Input video not found: {input_video}")

    # Create temp dir for palette (cleaned up automatically)
    temp_dir = tempfile.mkdtemp()
    palette_path = os.path.join(temp_dir, "palette.png")

    try:
        # Build base filter
        base_vf = f"fps={fps}"
        if scale:
            base_vf += f",scale={scale}:flags=lanczos"

        # Pass 1: Generate optimized 256-color palette from the exact segment
        cmd1 = [
            "ffmpeg", "-y",
            "-ss", start_time,
            "-i", input_video,
            "-to", end_time,
            "-vf", f"{base_vf},palettegen=max_colors=256",
            palette_path
        ]
        print("🎨 Generating optimal color palette...")
        subprocess.run(cmd1, check=True)

        # Pass 2: Render GIF using the palette with high-quality dithering
        cmd2 = [
            "ffmpeg", "-y",
            "-ss", start_time,
            "-i", input_video,
            "-i", palette_path,
            "-to", end_time,
            "-lavfi", f"{base_vf}[x];[x][1:v]paletteuse=dither=sierra2_4a",
            "-loop", "0",
            output_gif
        ]
        print("🖼️  Rendering high-quality GIF...")
        subprocess.run(cmd2, check=True)

        print(f"✅ Success: {output_gif}")
        file_size_kb = os.path.getsize(output_gif) / 1024
        print(f"📦 File size: {file_size_kb:.1f} KB")

    except subprocess.CalledProcessError as e:
        print(f"❌ FFmpeg failed. Check inputs and ffmpeg version.", file=sys.stderr)
        raise
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(
        description="Convert MP4 to high-quality GIF with precise in/out cuts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 3-second clip at 30 FPS, original resolution
  python mp4_to_gif.py video.mp4 out.gif 5.0 8.0 --fps 30

  # 2-second clip, scaled to 400px width, 24 FPS
  python mp4_to_gif.py input.mp4 clip.gif 00:00:10.500 00:00:12.500 --fps 24 --scale 400:-1

Note: Time format accepts seconds (float) or HH:MM:SS.microseconds
        """
    )
    parser.add_argument("input", help="Path to input MP4 video")
    parser.add_argument("output", help="Path to output GIF")
    parser.add_argument("start", help="Start time (e.g., 5.0 or 00:00:05.000)")
    parser.add_argument("end", help="End time (e.g., 8.0 or 00:00:08.000)")
    parser.add_argument("--fps", type=int, default=24, help="Target FPS (default: 24)")
    parser.add_argument("--scale", type=str, default=None, help="Resize (e.g., '320:-1' keeps aspect ratio)")

    args = parser.parse_args()

    check_ffmpeg()

    try:
        create_high_quality_gif(
            input_video=args.input,
            output_gif=args.output,
            start_time=args.start,
            end_time=args.end,
            fps=args.fps,
            scale=args.scale
        )
    except Exception as e:
        print(f"❌ Aborted: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()