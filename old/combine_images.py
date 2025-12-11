import cv2
import os
import glob
from moviepy import ImageSequenceClip, AudioFileClip

def create_video_from_images(image_folder, output_video_path, fps=60, resolution=(400, 400), audio_source=None):
    image_paths = sorted(glob.glob(os.path.join(image_folder, "*.png")))
    
    if not image_paths:
        print(f"No images found in {image_folder}")
        return

    print(f"Found {len(image_paths)} images. Processing...")

    # Read and resize images
    frames = []
    for path in image_paths:
        img = cv2.imread(path)
        if img is not None:
            # Resize
            img = cv2.resize(img, resolution)
            # Convert BGR to RGB (OpenCV uses BGR, MoviePy uses RGB)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            frames.append(img)

    print(f"Creating video from {len(frames)} frames...")
    
    clip = ImageSequenceClip(frames, fps=fps)
    
    if audio_source:
        if os.path.exists(audio_source):
            print(f"Adding audio from {audio_source}")
            try:
                # Load audio from the source file (can be video or audio file)
                audio = AudioFileClip(audio_source)
                
                # If audio is longer than video, cut it. 
                # If video is longer, audio will just stop (default behavior)
                if audio.duration > clip.duration:
                    audio = audio.subclipped(0, clip.duration)
                
                clip.audio = audio
            except Exception as e:
                print(f"Error adding audio: {e}")
        else:
            print(f"Audio source not found: {audio_source}")

    # Write video file
    # audio_codec='aac' is good for mp4
    clip.write_videofile(output_video_path, codec='libx264', audio_codec='aac', fps=fps, preset='medium', ffmpeg_params=['-pix_fmt', 'yuv420p'])
    
    print(f"Video saved to {output_video_path}")

if __name__ == "__main__":
    image_folder = r"C:\Users\elior\Desktop\obabifier_video\extracted_gif_frames"
    output_video = "output_video.mp4"
    # Replace this with the path to your video or audio file
    audio_source = r"C:\Users\elior\Desktop\obabifier_video\videos\jokerlovecar.mp4" 
    create_video_from_images(image_folder, output_video, fps=30, audio_source=audio_source)
