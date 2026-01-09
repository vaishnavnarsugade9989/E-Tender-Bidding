import speech_recognition as sr
import pyttsx3
import webbrowser
import pywhatkit
import os
import requests
import time

# Initialize recognizer and speech engine
recognizer = sr.Recognizer()
engine = pyttsx3.init()

def speak(text):
    engine.say(text)
    engine.runAndWait()

def recognize_speech():
    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source)
        try:
            audio = recognizer.listen(source, timeout=10)  # Increased timeout
            text = recognizer.recognize_google(audio)
            print("You said:", text)
            return text.lower()
        except sr.UnknownValueError:
            speak("Sorry, I couldn't understand. Please repeat.")
        except sr.RequestError:
            speak("There seems to be a network issue.")
        except sr.WaitTimeoutError:
            speak("No speech detected, try again.")
    return None

def get_duckduckgo_response(query):
    url = f"https://api.duckduckgo.com/?q={query}&format=json"
    try:
        response = requests.get(url)
        data = response.json()
        return data.get("AbstractText") or "I couldn't find an answer on DuckDuckGo."
    except Exception as e:
        print(f"Error fetching DuckDuckGo response: {e}")
        return "Sorry, I couldn't retrieve information right now."

def open_website(site_name):
    websites = {
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "facebook": "https://www.facebook.com",
        "twitter": "https://www.twitter.com",
        "instagram": "https://www.instagram.com",
        "linkedin": "https://www.linkedin.com",
    }
    
    for key in websites:
        if key in site_name:
            speak(f"Opening {key}")
            webbrowser.open(websites[key])
            return True
    return False

def play_music(song_name):
    try:
        speak(f"Playing {song_name} on YouTube.")
        pywhatkit.playonyt(song_name)
    except Exception as e:
        print(f"Error playing music: {e}")
        speak("Sorry, I couldn't play the music.")

def open_application(app_name):
    apps = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "command prompt": "cmd.exe",
    }
    
    if "my project" in app_name:
        # Opening your Python project
        speak("Opening your project.")
        os.system(r'python "c:\Users\DELL\OneDrive\Desktop\MINI PROJECT\database1\app.py"')  # Runs the Python script
        return True

    for key in apps:
        if key in app_name:
            speak(f"Opening {key}")
            os.system(apps[key])
            return True
    return False

def send_whatsapp_message(contact, message):
    try:
        speak(f"Sending WhatsApp message to {contact}.")
        pywhatkit.sendwhatmsg_instantly(contact, message)
        speak("Message sent.")
    except Exception as e:
        print(f"Error sending WhatsApp message: {e}")
        speak("Sorry, I couldn't send the message.")

def respond(text):
    if not text:
        return  
    if "hello" in text:
        speak("Hello! How can I assist you?")
    elif "how are you" in text:
        speak("I'm doing great! How about you?")
    elif "your name" in text:
        speak("I am Jarvis, your personal assistant.")
    elif "open" in text:
        if open_website(text): 
            return
        elif open_application(text):
            return
        else:
            speak("Sorry, I don't recognize that website or application.")
    elif "play music" in text or "play song" in text:
        song_name = text.replace("play music", "").replace("play song", "").strip()
        if song_name:
            play_music(song_name)
        else:
            speak("What song would you like me to play?")
    elif "send whatsapp" in text:
        speak("Who should I send the message to?")
        contact = recognize_speech()
        if contact:
            speak("What is the message?")
            message = recognize_speech()
            if message:
                send_whatsapp_message(contact, message)
    elif "bye" in text or "exit" in text:
        speak("Goodbye! Have a great day.")
        exit()
    elif "stop" in text:
        speak("I will wait for one minute before responding again.")
        time.sleep(60)
    else:
        speak("Let me check...")
        answer = get_duckduckgo_response(text)
        print("Jarvis:", answer)
        speak(answer)

if __name__ == "__main__":
    speak("Initializing Jarvis. How can I help you?")
    while True:
        user_input = recognize_speech()
        respond(user_input)
