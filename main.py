import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
from tensorflow.keras.preprocessing.image import img_to_array
import cv2
import matplotlib.pyplot as plt
from datetime import datetime, timedelta, time
import os
import yolov5
from threading import Thread
import torch
import time
from pygame import mixer
import base64
import datetime
from flask import Flask, render_template, Response, jsonify
import requests
import serial


app = Flask(__name__)

url='http://iotbegineer.com/api/sensors'

model1 = yolov5.load("Models/yolocff.pt")
sclasses = model1.names
device = 'cuda' if torch.cuda.is_available() else 'cpu'

def score_frame(frame):
    model1.to(device)
    frame = [frame]
    results = model1(frame)
    print(results)
    labels, cord = results.xyxyn[0][:, -1], results.xyxyn[0][:, :-1]
    return labels, cord


def location():
    url = "http://iotbegineer.com/api/locations"
    headers = {"username": "iotbegin010"}

    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        data = response.json()
        latitude = data["data"][0]["latitude"]
        longitude = data["data"][0]["longitude"]      
        sensor3_status = f"{latitude}, {longitude}"
    else:
        sensor3_status = f"Error: {response.status_code}"

    return sensor3_status


def class_to_label(x):
    return sclasses[int(x)]

fire_detected = False

def plot_boxes(results, frame):
    global fire_detected  

    labels, cord = results
    n = len(labels)
    print('n',n)
    x_shape, y_shape = frame.shape[1], frame.shape[0]

    for i in range(n):
        row = cord[i]
        if row[4] >= 0.2:
            x1, y1, x2, y2 = int(row[0] * x_shape), int(row[1] * y_shape), int(row[2] * x_shape), int(row[3] * y_shape)
            bgr = (0, 0, 255)
            cv2.rectangle(frame, (x1, y1), (x2, y2), bgr, 2)
            cv2.putText(frame, class_to_label(labels[i]), (x1, y1), cv2.FONT_HERSHEY_SIMPLEX, 1, bgr, 4)
            if data =='b':
                temperature = 'Normal'
            else:
                temperature = 'High'
            fire = 'Fire Detected'
            #result = location()
            #lat_lon_list = result.split(", ")
            #lat = lat_lon_list[0]
            #long = lat_lon_list[1]
            lat = '13.0373'
            long = '80.2123'
            now = datetime.datetime.now()
            datetime_string = str(now)
            date, time = datetime_string.split(" ")
            myobj={'sensor1':fire,'sensor2':temperature,'sensor3':lat,'sensor4':long}
            r = requests.post(url,json=myobj,headers={'username': 'iotbegin010','Content-Type':'application/json'})
            mixer.init()
            sound = mixer.Sound('fire_alarm.ogg')
            sound.play()
            print("fire is detected")
            break
        
    if n == 0:
            print('not work')
            #temperature = 'High'
            if data =='b':
                temperature = 'Normal'
            else:
                temperature = 'High'
            fire = 'Fire Not Detected'
##            result = location()
##            lat_lon_list = result.split(", ")
##            lat = lat_lon_list[0]
##            long = lat_lon_list[1]
            lat = '13.0373'
            long = '80.2123'
            now = datetime.datetime.now()
            datetime_string = str(now)
            date, time = datetime_string.split(" ")
            myobj={'sensor1':fire,'sensor2':temperature,'sensor3':lat,'sensor4':long}
            r = requests.post(url,json=myobj,headers={'username': 'iotbegin010','Content-Type':'application/json'})           
            fire_detected = True
        
    return frame
     

@app.route('/get_data')
def get_data():
    global data
    print('working')
    try:
        SerialObj = serial.Serial('COM7')
        print('work')
        SerialObj.baudrate = 9600
        SerialObj.bytesize = 8
        SerialObj.parity = 'N'
        SerialObj.stopbits = 1
        data = SerialObj.readline().decode('iso-8859-1').strip()
        SerialObj.close()
        print(data)
        #data = 'a'
        #if data == 'a':
            #generate_frames()

        color_class = 'red' if data == 'a' else 'green'

        return jsonify({'data': data, 'color_class': color_class})
    except Exception as e:
        return jsonify({'error': str(e)})

def generate_frames():
    camera = cv2.VideoCapture(0)
    while True:
        if camera is not None:
            
            success, frame = camera.read()
            results = score_frame(frame)
            frame = plot_boxes(results, frame)
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            
@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/camera')
def camera():
    return render_template('camera.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    app.run(port=900)   
#sms alert
# Add this import
from twilio.rest import Client
import smtplib
from email.mime.text import MIMEText

# ---------- SMS Alert ----------
def send_sms_alert(message):
    account_sid = "your_twilio_sid"
    auth_token = "your_twilio_auth_token"
    client = Client(account_sid, auth_token)
    client.messages.create(
        body=message,
        from_="+1234567890",  # Twilio number
        to="+91xxxxxxxxxx"    # Your number
    )
    print("SMS Alert Sent!")

# ---------- Email Alert ----------
def send_email_alert(subject, body):
    sender_email = "youremail@gmail.com"
    sender_pass = "yourpassword"
    receiver_email = "receiver@gmail.com"
    
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = receiver_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender_email, sender_pass)
        server.send_message(msg)
    print("Email Alert Sent!")
if fire_detected:
    send_sms_alert("🔥 Fire detected! Check your system immediately.")
    send_email_alert("Fire Alert", "A fire has been detected at your monitored location.")
import csv

def log_data_to_csv(fire, temperature, lat, long):
    filename = "fire_logs.csv"
    fieldnames = ["Timestamp", "Fire", "Temperature", "Latitude", "Longitude"]
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Append data to CSV
    with open(filename, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0:  # Write header if file empty
            writer.writeheader()
        writer.writerow({
            "Timestamp": timestamp,
            "Fire": fire,
            "Temperature": temperature,
            "Latitude": lat,
            "Longitude": long
        })
    print("Data logged successfully!")
    #Add Google Maps Location in Frontend
<!-- Inside camera.html -->
<div id="map" style="height:400px;width:100%;"></div>
<script>
function initMap() {
  var fireLocation = { lat: 13.0373, lng: 80.2123 }; // dynamic later
  var map = new google.maps.Map(document.getElementById('map'), { zoom: 12, center: fireLocation });
  var marker = new google.maps.Marker({ position: fireLocation, map: map, title: 'Fire Detected!' });
}
</script>
<script src="https://maps.googleapis.com/maps/api/js?key=YOUR_GOOGLE_MAPS_API&callback=initMap" async defer></script>
#fire detection confidence
confidence = row[4]
cv2.putText(frame, f"{class_to_label(labels[i])} ({confidence:.2f})", 
            (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, bgr, 2)
@app.route('/dashboard')
def dashboard():
    logs = []
    with open("fire_logs.csv", "r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            logs.append(row)
    return render_template("dashboard.html", logs=logs)
#auto stop alaram
def play_alarm():
    mixer.init()
    sound = mixer.Sound('fire_alarm.ogg')
    sound.play()
    time.sleep(5)
    sound.stop()
