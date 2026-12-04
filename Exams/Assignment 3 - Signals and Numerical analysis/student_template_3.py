"""
CULMINATING ASSIGNMENT 3: Musical Note Detection

Create a program which detects the note being played from the given audio file based on its frequency.
It is up to you to employ an appropriate methodology to process the audio signal and detect the note.
The relevant data file is named "Guitar-note-1.wav" and is located in data > musical-notes.
In the same directory, we also provide a reference for the corresponding frequencies of each note.

Your code needs to be successful as well as sufficiently commented/documented to receive full credit.
We have provided a possible method for converting the .wav file to usable data below.
All file paths need to be relative and execute from this file's directory;
the Visual Studio Code setting "Python > Terminal: Execute in File Dir" 
must be enabled in File > Preferences > Settings.

See Canvas for additional requirements.
"""

from scipy.io import wavfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import butter, sosfiltfilt, find_peaks
from pathlib import Path
# Set the file path relative to the Python script
data_path = Path(__file__).resolve().parents[2] / "data" / "musical-notes"

# TASK 1: Read the audio file and plot the original signal
def load_audio(filename):

    # Read the WAV file and save the sample rate and audio data
    sample_rate, audio = wavfile.read(data_path / filename)

    # Convert the audio data to float for calculations
    audio = audio.astype(float)

    # If the audio has two channels, combine them into one
    if audio.ndim == 2:
        audio = np.mean(audio, axis=1)

    # Normalize the amplitude so the values are between -1 and 1
    maximum = np.max(np.abs(audio))
    if maximum > 0:
        audio = audio / maximum

    # Calculate the time of each sample using the sample rate
    time = np.arange(len(audio)) / sample_rate

    # Return the sample rate, time, and audio data
    return sample_rate, time, audio


# Create a plot showing the entire audio recording
def plot_original(time, audio, filename):

    # Create the figure
    plt.figure(figsize=(12, 4))

    # Plot the original audio amplitude over time
    plt.plot(time, audio, label="Original Signal")

    # Add the graph labels, title, legend, and grid
    plt.xlabel("Time (s)")
    plt.ylabel("Normalized Amplitude")
    plt.title("Original Audio Signal - " + filename)
    plt.legend()
    plt.grid()
    plt.tight_layout()

    # Display the graph
    plt.show()


# TASK 2: Process the audio signal using a digital filter
def process_signal(audio, sample_rate):

    # Remove the average value to center the signal around zero
    audio = audio - np.mean(audio)

    # Set the upper frequency limit without exceeding the Nyquist frequency
    upper = min(1500, sample_rate * 0.45)

    # Create a fourth-order Butterworth bandpass filter
    # The filter keeps frequencies between 30 Hz and the upper limit
    # This helps remove low-frequency noise and high-frequency interference
    sos = butter(4, [30, upper], btype="bandpass", fs=sample_rate, output="sos")

    # Apply the filter in both directions to avoid phase shifting
    filtered = sosfiltfilt(sos, audio)

    # Return the filtered audio signal
    return filtered


# Plot a short section of the original and filtered signals
def plot_processed(time, audio, filtered, filename, frequency):

    # Calculate the time needed to display approximately five periods
    duration = 5 / frequency

    # Start at 25% of the recording to avoid the initial guitar attack
    start_time = time[-1] * 0.25

    # Calculate the end time for the selected section
    end_time = start_time + duration

    # Select only the samples within the time interval
    selected = (time >= start_time) & (time <= end_time)

    # Create a new figure
    plt.figure(figsize=(12, 4))

    # Plot the original signal with some transparency
    plt.plot(time[selected], audio[selected], label="Original Signal", alpha=0.6)

    # Plot the filtered signal over the same time interval
    plt.plot(time[selected], filtered[selected], label="Filtered Signal")

    # Add labels, title, legend, and grid
    plt.xlabel("Time (s)")
    plt.ylabel("Normalized Amplitude")
    plt.title("Original vs Filtered - " + filename)
    plt.legend()
    plt.grid()
    plt.tight_layout()

    # Display the graph
    plt.show()


# TASK 3: Detect the main frequency of the audio signal
def detect_frequency(filtered, sample_rate):

    # Find the total number of samples in the recording
    n = len(filtered)

    # Select a section starting 25% into the recording
    # Use up to 0.5 seconds of data for frequency detection
    start = int(n * 0.25)
    end = min(n, start + int(sample_rate * 0.5))

    # Store the selected section of the filtered signal
    segment = filtered[start:end]

    # Remove the average value from the selected section
    segment = segment - np.mean(segment)

    # Import the correlation function from scipy
    from scipy.signal import correlate

    # Calculate autocorrelation to find repeating patterns
    # A repeating pattern indicates the period of the musical note
    correlation = correlate(segment, segment, mode="full", method="fft")

    # Keep only the positive lag values
    correlation = correlation[len(segment)-1:]

    # Set the minimum and maximum frequencies to search
    min_frequency = 30
    max_frequency = min(1500, sample_rate / 2)

    # Convert the frequency limits into sample lag limits
    # Frequency and period are inversely related
    min_lag = max(1, int(sample_rate / max_frequency))
    max_lag = min(len(correlation)-1, int(sample_rate / min_frequency))

    # Find peaks in the autocorrelation values
    # Peaks represent possible repeating periods
    peaks, properties = find_peaks(correlation[min_lag:max_lag+1], prominence=0)

    # Adjust peak indices to match the original correlation array
    peaks = peaks + min_lag

    # Check whether any repeating patterns were detected
    if len(peaks) == 0:
        raise ValueError("No frequency detected")

    # Select the peak with the highest correlation value
    best_peak = peaks[np.argmax(correlation[peaks])]

    # Calculate frequency using sample rate divided by the period
    frequency = sample_rate / best_peak

    # Return the detected frequency in Hz
    return frequency


# Compare the detected frequency to the reference note frequencies
def find_note(frequency):

    # Read the CSV file containing musical notes and frequencies
    reference = pd.read_csv(data_path / "note-frequencies-reference.csv")

    # Store the musical note names from the first column
    notes = reference.iloc[:, 0].astype(str)

    # Store the reference frequencies from the second column
    # Convert the values to numbers for calculations
    frequencies = pd.to_numeric(reference.iloc[:, 1], errors="coerce")

    # Remove any rows containing invalid frequency values
    valid = frequencies.notna() & (frequencies > 0)
    notes = notes[valid].to_numpy()
    frequencies = frequencies[valid].to_numpy()

    # Calculate the difference between the detected frequency
    # and each reference frequency using musical semitones
    differences = abs(12 * np.log2(frequencies / frequency))

    # Find the reference frequency with the smallest difference
    index = np.argmin(differences)

    # Return the musical note associated with that frequency
    return notes[index]


# Analyze one audio recording
def analyze_file(filename, show_plots=False):

    # Load the audio file and its sampling information
    sample_rate, time, audio = load_audio(filename)

    # Apply the bandpass filter to the original audio
    filtered = process_signal(audio, sample_rate)

    # Calculate the fundamental frequency of the filtered signal
    frequency = detect_frequency(filtered, sample_rate)

    # Match the frequency to the closest musical note
    note = find_note(frequency)

    # Print the results for the recording
    print("\nFile:", filename)
    print("Frequency:", round(frequency, 2), "Hz")
    print("Musical Note:", note)

    # Generate the required plots when requested
    if show_plots:

        # Task 1: Plot the entire original audio recording
        plot_original(time, audio, filename)

        # Task 2: Compare the original and filtered signals
        plot_processed(time, audio, filtered, filename, frequency)

    # Return the frequency and musical note
    return frequency, note


# Main function to analyze all five audio recordings
def main():

    # Find all WAV files in the musical-notes folder
    files = sorted(data_path.glob("*.wav"))

    # Create an empty list to store the results
    results = []

    # Loop through each recording in the folder
    for filepath in files:

        # Get the file name without the full folder path
        filename = filepath.name

        # Only generate plots for Guitar-note-1
        # This is the recording required for the report
        show_plots = filename == "Guitar-note-1.wav"

        # Analyze the recording and store the detected results
        frequency, note = analyze_file(filename, show_plots)

        # Add the results to the list
        results.append([filename, round(frequency, 2), note])

    # Create a table containing the results for all recordings
    results_table = pd.DataFrame(
        results,
        columns=["File Name", "Detected Frequency (Hz)", "Musical Note"])

    # Print the completed results table
    print("\nFINAL RESULTS")
    print(results_table.to_string(index=False))


# Run the main function when the Python file is executed
if __name__ == "__main__":
    main()
