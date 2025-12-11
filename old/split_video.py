import cv2
import os
import subprocess
import concurrent.futures
from PIL import Image

def extract_frame_from_gif(gif_path, frame_index, output_path):
    """Extract a specific frame from a GIF and save it as an image."""
    try:
        with Image.open(gif_path) as gif:
            gif.seek(frame_index)
            gif.save(output_path)
            return True
    except Exception as e:
        print(f"Error extracting frame {frame_index} from {gif_path}: {e}")
        return False

def extract_audio(video_path, audio_output_path):
    """Extract audio from video file using ffmpeg."""
    try:
        subprocess.run([
            'ffmpeg', '-i', video_path, '-q:a', '9', '-n',
            audio_output_path
        ], check=True, capture_output=True)
        print(f"Audio extracted to {audio_output_path}")
        return True
    except Exception as e:
        print(f"Error extracting audio: {e}")
        return False

def create_video_from_frames(frames_dir, output_video, fps=30):
    """Create a video from a folder of image frames using ffmpeg."""
    try:
        # Get the frame pattern
        frames_pattern = os.path.join(frames_dir, 'extracted_%04d.png')
        
        subprocess.run([
            'ffmpeg', '-framerate', str(fps), '-i', frames_pattern,
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-n',
            output_video
        ], check=True, capture_output=True)
        print(f"Video created: {output_video}")
        return True
    except Exception as e:
        print(f"Error creating video from frames: {e}")
        return False

def combine_video_and_audio(video_path, audio_path, output_path):
    """Combine video and audio using ffmpeg."""
    try:
        subprocess.run([
            'ffmpeg', '-i', video_path, '-i', audio_path,
            '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
            '-shortest', '-n', output_path
        ], check=True, capture_output=True)
        print(f"Final video created: {output_path}")
        return True
    except Exception as e:
        print(f"Error combining video and audio: {e}")
        return False

def process_single_frame(current_frame, total_frames, image_path, obamify_exe, gif_output_dir, extracted_gif_frames_dir):
    gif_name = f'frame_{current_frame:04d}.gif'
    gif_path = os.path.join(gif_output_dir, gif_name)
    
    try:
        subprocess.run([obamify_exe, image_path, gif_path], check=True)
        
        # Extract frame from GIF that corresponds to original frame position
        if extracted_gif_frames_dir:
            extracted_frame_path = os.path.join(extracted_gif_frames_dir, f'extracted_{current_frame:04d}.png')

            frametoextract = int((current_frame / total_frames) * 139)
            extract_frame_from_gif(gif_path, frametoextract, extracted_frame_path)
        
        if current_frame % 100 == 0:
            print(f"Processed {gif_name}...")
    except subprocess.CalledProcessError as e:
        print(f"Error processing frame {current_frame}: {e}")
    except Exception as e:
        print(f"Error in process_single_frame for frame {current_frame}: {e}")

def split_video_to_frames(video_path, output_folder, obamify_exe=None, gif_output_dir=None, extracted_gif_frames_dir=None):
    # 1. Create the output folder if it doesn't exist
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        print(f"Created output folder: {output_folder}")

    # Create output directory for GIFs if it doesn't exist
    if obamify_exe and gif_output_dir:
        if not os.path.exists(gif_output_dir):
            os.makedirs(gif_output_dir)
        if extracted_gif_frames_dir and not os.path.exists(extracted_gif_frames_dir):
            os.makedirs(extracted_gif_frames_dir)

    # 2. Capture the video
    cam = cv2.VideoCapture(video_path)
    
    # Check if video opened successfully
    if not cam.isOpened():
        print("Error: Could not open video.")
        return

    # Get video properties (optional, for progress)
    total_frames = int(cam.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Total frames to process: {total_frames}")

    current_frame = 0

    # Use ThreadPoolExecutor to run obamify in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = []
        while True:
            # 3. Read a single frame
            ret, frame = cam.read()

            # If 'ret' is True, we successfully read a frame
            if ret:
                # Resize frame to 1024x1024
                resized_frame = cv2.resize(frame, (1024, 1024))
                
                # Create a filename with zero padding (e.g., frame_0001.jpg)
                # :04d means 4 digits, filled with zeros (0-9999 frames)
                name = f'frame_{current_frame:04d}.jpg'
                path = os.path.join(output_folder, name)
                
                # Save the image
                cv2.imwrite(path, resized_frame)
                
                # Process with obamify if executable path provided
                if obamify_exe and gif_output_dir:
                    future = executor.submit(process_single_frame, current_frame, total_frames, path, obamify_exe, gif_output_dir, extracted_gif_frames_dir)
                    futures.append(future)
                
                # Optional: Print progress every 100 frames
                elif current_frame % 100 == 0:
                    print(f"Saved {name}...")
                
                current_frame += 1
            else:
                # End of video
                break
        
        # Wait for all tasks to complete
        if futures:
            concurrent.futures.wait(futures)

    # 4. Release the video capture object
    cam.release()
    cv2.destroyAllWindows()
    print(f"Done! Extracted {current_frame} frames to '{output_folder}'.")
    
    # Get FPS from original video for later use
    return int(cam.get(cv2.CAP_PROP_FPS)) if cam.isOpened() else 30

# --- Configuration ---
video_file = r'videos\jokerlovecar.mp4'  # Replace with your video filename
output_dir = 'extracted_frames' # The folder where images will be saved
obamify_exe = r"C:\Users\elior\Desktop\obabifier_video\obamify\target\release\obamify.exe"  # Path to obamify executable
gif_output_dir = 'processed_gifs'  # The folder where GIFs will be saved
extracted_gif_frames_dir = 'extracted_gif_frames'  # The folder where extracted frames from GIFs will be saved

if __name__ == "__main__":
    # Process video
    fps = split_video_to_frames(video_file, output_dir, obamify_exe, gif_output_dir, extracted_gif_frames_dir)
    
    # Extract audio from original video
    audio_path = 'extracted_audio.aac'
    extract_audio(video_file, audio_path)
    
    # Create video from extracted frames
    temp_video = 'temp_video.mp4'
    create_video_from_frames(extracted_gif_frames_dir, temp_video, fps)
    
    # Combine video with audio
    final_output = 'output_obamified.mp4'
    combine_video_and_audio(temp_video, audio_path, final_output)
    
    print(f"\nFinal video saved as: {final_output}")

    
    
