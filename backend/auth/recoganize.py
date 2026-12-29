import os
import time
import cv2

from backend.config import (BLINK_CLOSED, BLINK_OPEN, FACE_MATCH_FRAMES, FACE_MATCH_LIMIT,
                            FACE_TIMEOUT, MODELS_DIR)

MODEL_PATH = "backend\\auth\\trainer\\trainer.yml"


BLINK_MODEL_PATH = os.path.join(MODELS_DIR, "face_landmarker.task")


class BlinkDetector:
    """Sees eyes open, then closed, then open again. A printed photo can't do that."""

    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        self.mp = mp
        with open(BLINK_MODEL_PATH, "rb") as file:
            options = vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_buffer=file.read()), output_face_blendshapes=True)
        self.landmarker = vision.FaceLandmarker.create_from_options(options)
        self.reset()

    def reset(self):
        self.stage = 0  # 0 waiting for open eyes, 1 for closed, 2 for open again

    def closed_score(self, face):
        image = self.mp.Image(self.mp.ImageFormat.SRGB, cv2.cvtColor(face, cv2.COLOR_BGR2RGB))
        shapes = self.landmarker.detect(image).face_blendshapes
        if not shapes:
            return None
        scores = {shape.category_name: shape.score for shape in shapes[0]}
        return min(scores["eyeBlinkLeft"], scores["eyeBlinkRight"])

    def blinked(self, face):
        score = self.closed_score(face)
        if score is None:
            self.reset()
        elif self.stage == 0 and score < BLINK_OPEN:
            self.stage = 1
        elif self.stage == 1 and score > BLINK_CLOSED:
            self.stage = 2
        elif self.stage == 2 and score < BLINK_OPEN:
            return True
        return False


def AuthenticateFace(on_match=None, limit=FACE_MATCH_LIMIT, should_stop=lambda: False):
    """Return 1 when a known face is seen and blinks, 0 when that does not happen in time.

    on_match is called once, when the face is known and a blink is needed.
    """
    if not os.path.exists(MODEL_PATH):
        raise RuntimeError("Face unlock is not set up. Follow the README to train your face")

    if not os.path.exists(BLINK_MODEL_PATH):
        raise RuntimeError("The blink check is not set up. Run the model setup in the README")
    blink = BlinkDetector()
    asked = False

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
    while time.monotonic() < deadline and not should_stop():

        ret, img = cam.read()  # read the frames using the above created object

        if not ret:
            time.sleep(0.05)
            continue

        frame = img.copy()  # clean copy, without the labels drawn below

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
            blink.reset()

        for(x, y, w, h) in faces:

            # used to draw a rectangle on any image
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # to predict on every single image
            id, accuracy = recognizer.predict(converted_image[y:y+h, x:x+w])

            best = accuracy if best is None else min(best, accuracy)

            # Check if accuracy is below FACE_MATCH_LIMIT ==> "0" is perfect match
            if (accuracy < limit):
                id = names[id] if 0 < id < len(names) else "user " + str(id)
                accuracy = "  {0}%".format(round(100 - accuracy))
                if len(faces) == 1:
                    matches += 1
            else:
                id = "unknown"
                accuracy = "  {0}%".format(round(100 - accuracy))
                matches = 0
                blink.reset()

            cv2.putText(img, str(id), (x+5, y-5), font, 1, (255, 255, 255), 2)
            cv2.putText(img, str(accuracy), (x+5, y+h-5),
                        font, 1, (255, 255, 0), 1)

        # cv2.imshow('camera', img)

        k = cv2.waitKey(10) & 0xff  # Press 'ESC' for exiting video
        if k == 27:
            break
        if matches >= FACE_MATCH_FRAMES:
            if not asked and on_match:
                on_match()
            asked = True
            x, y, w, h = faces[0]
            pad = w // 3  # check the matched face only, not anyone beside it
            face = frame[max(0, y-pad):y+h+pad, max(0, x-pad):x+w+pad]
            if blink.blinked(face.copy()):
                flag = 1
                break
            

    # Do a bit of cleanup
    
    if best is None:
        print("Face check: no face seen")
    else:
        print(f"Face check: best score {best:.0f}, limit {limit}")
    cam.release()
    cv2.destroyAllWindows()
    return flag

# AuthenticateFace()
 