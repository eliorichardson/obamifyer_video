import cv2
import os
import subprocess
import concurrent.futures
import glob
from PIL import Image
from moviepy import ImageSequenceClip, AudioFileClip

# --- Configuration ---
# You can change these paths as needed
VIDEO_FILE = r'videos\jokerlovecar.mp4'  # Input video file
OBAMIFY_EXE = r"C:\Users\elior\Desktop\obabifier_video\obamify\target\release\obamify.exe"
OUTPUT_VIDEO = "output_obamified.mp4"

# Working directories
EXTRACTED_FRAMES_DIR = 'extracted_frames'
PROCESSED_GIFS_DIR = 'processed_gifs'
EXTRACTED_GIF_FRAMES_DIR = 'extracted_gif_frames'

def extract_frame_from_gif(gif_path, frame_index, output_path):
    """Extract a specific frame from a GIF and save it as an image."""
    try:
        with Image.open(gif_path) as gif:
            gif.seek(frame_index)
            gif.save(output_path)
            return True
    except Exception as e:
        # Some GIFs might be shorter than expected or corrupt
        # print(f"Error extracting frame {frame_index} from {gif_path}: {e}")
        return False

def process_single_frame(current_frame, total_frames, image_path, obamify_exe, gif_output_dir, extracted_gif_frames_dir):
    """Runs obamify on a single frame and extracts the result."""
    gif_name = f'frame_{current_frame:04d}.gif'
    gif_path = os.path.join(gif_output_dir, gif_name)
    
    try:
        # Run obamify executable
        # This assumes obamify takes: [executable] [input_image] [output_gif]
        subprocess.run([obamify_exe, image_path, gif_path], check=True, capture_output=True)
        
        # Extract frame from GIF that corresponds to original frame position
        if extracted_gif_frames_dir:
            extracted_frame_path = os.path.join(extracted_gif_frames_dir, f'extracted_{current_frame:04d}.png')

            # Logic to map video progress to GIF frame (0-139)
            # This creates the "morphing" effect over time if the GIFs are cyclic
            frametoextract = int((current_frame / total_frames) * 139)
            extract_frame_from_gif(gif_path, frametoextract, extracted_frame_path)
        
        if current_frame % 50 == 0:
            print(f"Processed frame {current_frame}...")
            
    except subprocess.CalledProcessError as e:
        print(f"Error running obamify on frame {current_frame}: {e}")
    except Exception as e:
        print(f"Error in process_single_frame for frame {current_frame}: {e}")

def split_and_process_video(video_path, output_folder, obamify_exe, gif_output_dir, extracted_gif_frames_dir):
    """Splits video into frames and processes them in parallel."""
    
    # Create directories
    for folder in [output_folder, gif_output_dir, extracted_gif_frames_dir]:
        if folder and not os.path.exists(folder):
            os.makedirs(folder)
            print(f"Created folder: {folder}")

    cam = cv2.VideoCapture(video_path)
    if not cam.isOpened():
        print(f"Error: Could not open video {video_path}")
        return None

    total_frames = int(cam.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cam.get(cv2.CAP_PROP_FPS)
    if fps == 0: fps = 30 # Fallback
    
    print(f"Processing {video_path}")
    print(f"Total frames: {total_frames}, FPS: {fps}")

    current_frame = 0
    
    # Use ThreadPoolExecutor for parallel processing
    # Adjust max_workers based on your CPU capabilities
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = []
        while True:
            ret, frame = cam.read()
            if not ret:
                break

            # Resize frame to 1024x1024 (required for obamify input usually)
            resized_frame = cv2.resize(frame, (1024, 1024))
            
            name = f'frame_{current_frame:04d}.jpg'
            path = os.path.join(output_folder, name)
            cv2.imwrite(path, resized_frame)
            
            # Submit processing task
            future = executor.submit(
                process_single_frame, 
                current_frame, 
                total_frames, 
                path, 
                obamify_exe, 
                gif_output_dir, 
                extracted_gif_frames_dir
            )
            futures.append(future)
            
            current_frame += 1
        
        print("All frames extracted. Waiting for processing to complete...")
        concurrent.futures.wait(futures)

    cam.release()
    cv2.destroyAllWindows()
    print("Video splitting and processing complete.")
    return fps

def create_final_video(image_folder, output_video_path, fps, resolution=(400, 400), audio_source=None):
    """Combines processed images into a video with audio."""
    image_paths = sorted(glob.glob(os.path.join(image_folder, "*.png")))
    
    if not image_paths:
        print(f"No images found in {image_folder}")
        return

    print(f"Found {len(image_paths)} processed frames. Creating video...")

    # Read and resize images for MoviePy
    frames = []
    for path in image_paths:
        img = cv2.imread(path)
        if img is not None:
            # Resize to final resolution
            img = cv2.resize(img, resolution)
            # Convert BGR to RGB (OpenCV uses BGR, MoviePy uses RGB)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            frames.append(img)

    if not frames:
        print("No valid frames loaded.")
        return

    clip = ImageSequenceClip(frames, fps=fps)
    
    if audio_source and os.path.exists(audio_source):
        print(f"Adding audio from {audio_source}")
        try:
            audio = AudioFileClip(audio_source)
            # Match audio duration to video duration
            if audio.duration > clip.duration:
                audio = audio.subclipped(0, clip.duration)
            clip.audio = audio
        except Exception as e:
            print(f"Warning: Could not add audio: {e}")
    else:
        print("No audio source found or provided.")
    
    print(f"Writing video to {output_video_path}...")
    # Using libx264 and yuv420p for maximum compatibility (Discord, etc.)
    clip.write_videofile(
        output_video_path, 
        codec='libx264', 
        audio_codec='aac', 
        fps=fps, 
        preset='medium', 
        ffmpeg_params=['-pix_fmt', 'yuv420p']
    )
    print("Done!")

if __name__ == "__main__":
    print("Starting full process...")
    
    # 1. Split video, run obamify, extract frames
    fps = split_and_process_video(
        VIDEO_FILE, 
        EXTRACTED_FRAMES_DIR, 
        OBAMIFY_EXE, 
        PROCESSED_GIFS_DIR, 
        EXTRACTED_GIF_FRAMES_DIR
    )
    
    if fps:
        # 2. Combine extracted frames into final video
        create_final_video(
            EXTRACTED_GIF_FRAMES_DIR, 
            OUTPUT_VIDEO, 
            fps=fps, 
            resolution=(400, 400), 
            audio_source=VIDEO_FILE
        )
