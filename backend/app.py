from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import YOLO
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import io, os, uuid

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load YOLO detection model
model = YOLO("best.pt")

@app.post("/analyze/")
async def analyze_image(file: UploadFile = File(...)):
    image = Image.open(io.BytesIO(await file.read())).convert("RGB")

    # Run detection
    results = model(image)
    detections = []

    draw = ImageDraw.Draw(image)

    for box in results[0].boxes:
        cls_id = int(box.cls.item())
        conf = float(box.conf.item()) * 100
        label = model.names[cls_id]

        # Get bounding box coordinates
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        draw.rectangle([x1, y1, x2, y2], outline="red", width=3)
        draw.text((x1, y1 - 10), f"{label} {conf:.1f}%", fill="red")

        detections.append({
            "label": label,
            "confidence": round(conf, 2),
            "bbox": [x1, y1, x2, y2]
        })

    # Save annotated image
    annotated_path = f"reports/annotated_{uuid.uuid4().hex}.jpg"
    os.makedirs("reports", exist_ok=True)
    image.save(annotated_path)

    # If at least one fake detected → mark deepfake
    is_deepfake = any(d["label"].lower() == "fake" for d in detections)
    avg_confidence = round(sum(d["confidence"] for d in detections) / len(detections), 2) if detections else 0

    return {
        "isDeepfake": is_deepfake,
        "confidenceScore": avg_confidence,
        "processingTime": "0.5 seconds",
        "anomalies": detections,
        "annotatedImage": annotated_path  # return path for PDF embedding
    }


@app.post("/download-report/")
async def download_report(result: dict):
    filename = f"report_{uuid.uuid4().hex}.pdf"
    filepath = os.path.join("reports", filename)
    os.makedirs("reports", exist_ok=True)

    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(180, height - 50, "Deepfake Detection Report")

    # Metadata
    c.setFont("Helvetica", 12)
    y = height - 100
    c.drawString(50, y, f"Prediction: {'Deepfake' if result['isDeepfake'] else 'Authentic'}")
    y -= 20
    c.drawString(50, y, f"Confidence Score: {result['confidenceScore']}%")
    y -= 20
    c.drawString(50, y, f"Processing Time: {result['processingTime']}")

    # Anomalies
    y -= 40
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Detected Anomalies:")
    c.setFont("Helvetica", 12)
    y -= 20

    if result["anomalies"]:
        for anomaly in result["anomalies"]:
            c.drawString(60, y, f"- {anomaly['label']} (Confidence: {anomaly['confidence']}%)")
            y -= 20
    else:
        c.drawString(60, y, "No anomalies detected.")

    # Insert annotated image
    if "annotatedImage" in result and os.path.exists(result["annotatedImage"]):
        y -= 40
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y, "Annotated Image:")
        y -= 250  # space for image

        img = ImageReader(result["annotatedImage"])
        c.drawImage(img, 100, y, width=400, height=250, preserveAspectRatio=True)

    c.save()
    return FileResponse(filepath, filename="deepfake_report.pdf", media_type="application/pdf")
