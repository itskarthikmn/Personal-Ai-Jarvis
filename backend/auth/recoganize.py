import os
import time
import cv2

from backend.config import FACE_MATCH_FRAMES, FACE_MATCH_LIMIT, FACE_TIMEOUT

MODEL_PATH = "backend\\auth\\trainer\\trainer.yml"


def AuthenticateFace():
    """Return 1 when a known face is seen, 0 when none is seen in time."""
    if not os.path.exists(MODEL_PATH):
        raise RuntimeError("Face unlock is not set up. Follow the README to train your face")

    flag = 0
    # Local Binary Patterns Histograms
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    recognizer.read(MODEL_PATH)  # load trained model
    cascadePath = "backend\\auth\\haarcascade_frontalface_default.xml"
    # initializing haar cascade for object detection approach
    faceCascade = cv2.CascadeClassifier(cascadePath)

    font = cv2.FONT_HERSHEY_SIMPLEX  # denotes the font type


    id = 1  # number of persons you want to Recognize


    names = ['', 'Karthik_mn']  # names, leave first empty bcz counter starts from 0


    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # cv2.CAP_DSHOW to remove warning
    if not cam.isOpened():
        cam.release()
        raise RuntimeError("Camera not available")
    cam.set(3, 640)  # set video FrameWidht
    cam.set(4, 480)  # set video FrameHeight

    # Define min window size to be recognized as a face
    minW = 0.1*cam.get(3)
    minH = 0.1*cam.get(4)

    # flag = True

    matches = 0  # matching frames in a row
    best = None  # closest score seen, printed to help tune FACE_MATCH_LIMIT
    deadline = time.monotonic() + FACE_TIMEOUT
    while time.monotonic() < deadline:

        ret, img = cam.read()  # read the frames using the above created object

        if not ret:
            time.sleep(0.05)
            continue

        # The function converts an input image from one color space to another
        converted_image = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        faces = faceCascade.detectMultiScale(
            converted_image,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(int(minW), int(minH)),
        )

        if len(faces) != 1:
            matches = 0  # unlock only for one clear face

        for(x, y, w, h) in faces:

            # used to draw a rectangle on any image
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # to predict on every single image
            id, accuracy = recognizer.predict(converted_image[y:y+h, x:x+w])

            best = accuracy if best is None else min(best, accuracy)

            # Check if accuracy is below FACE_MATCH_LIMIT ==> "0" is perfect match
            if (accuracy < FACE_MATCH_LIMIT):
                id = names[id] if 0 < id < len(names) else "user " + str(id)
                accuracy = "  {0}%".format(round(100 - accuracy))
                if len(faces) == 1:
                    matches += 1
            else:
                id = "unknown"
                accuracy = "  {0}%".format(round(100 - accuracy))
                matches = 0

            cv2.putText(img, str(id), (x+5, y-5), font, 1, (255, 255, 255), 2)
            cv2.putText(img, str(accuracy), (x+5, y+h-5),
                        font, 1, (255, 255, 0), 1)

        # cv2.imshow('camera', img)

        k = cv2.waitKey(10) & 0xff  # Press 'ESC' for exiting video
        if k == 27:
            break
        if matches >= FACE_MATCH_FRAMES:
            flag = 1
            break
            

    # Do a bit of cleanup
    
    if best is None:
        print("Face check: no face seen")
    else:
        print(f"Face check: best score {best:.0f}, limit {FACE_MATCH_LIMIT}")
    cam.release()
    cv2.destroyAllWindows()
    return flag

# AuthenticateFace()
 