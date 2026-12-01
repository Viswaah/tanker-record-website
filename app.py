from flask import Flask, render_template, request, send_file, flash, redirect, url_for
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from werkzeug.utils import secure_filename
from io import BytesIO
from datetime import datetime
from PIL import Image
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def clean(value):
    return (value or "").strip()

def parse_number(value):
    value = clean(value)
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None

def fmt_number(value):
    if value is None:
        return ""
    return f"{value:g}"

@app.route("/")
def index():
    today = datetime.now()
    return render_template("index.html", today=today.strftime("%Y-%m-%d"),
                           day=today.strftime("%A"))

@app.route("/generate", methods=["POST"])
def generate():
    data = {
        "date": clean(request.form.get("date")),
        "day": clean(request.form.get("day")),
        "ms_quantity": clean(request.form.get("ms_quantity")),
        "hsd_quantity": clean(request.form.get("hsd_quantity")),
        "tanker_number": clean(request.form.get("tanker_number")),
        "tanker_name": clean(request.form.get("tanker_name")),
        "driver_name": clean(request.form.get("driver_name")),
        "driver_number": clean(request.form.get("driver_number")),
        "invoice_number": clean(request.form.get("invoice_number")),
        "depot_out": clean(request.form.get("depot_out")),
        "pump_in": clean(request.form.get("pump_in")),
        "pump_out": clean(request.form.get("pump_out")),
        "ms_invoice_density": clean(request.form.get("ms_invoice_density")),
        "ms_load_density": clean(request.form.get("ms_load_density")),
        "hsd_invoice_density": clean(request.form.get("hsd_invoice_density")),
        "hsd_load_density": clean(request.form.get("hsd_load_density")),
        "ms_opening_dip": clean(request.form.get("ms_opening_dip")),
        "ms_closing_dip": clean(request.form.get("ms_closing_dip")),
        "hsd_opening_dip": clean(request.form.get("hsd_opening_dip")),
        "hsd_closing_dip": clean(request.form.get("hsd_closing_dip")),
    }

    required = ["date", "tanker_number", "driver_name", "invoice_number"]
    missing = [field for field in required if not data[field]]
    if missing:
        flash("Please complete the required fields: Date, Tanker Lorry Number, Driver Name and Invoice Number.")
        return redirect(url_for("index"))

    ms_inv = parse_number(data["ms_invoice_density"])
    ms_load = parse_number(data["ms_load_density"])
    hsd_inv = parse_number(data["hsd_invoice_density"])
    hsd_load = parse_number(data["hsd_load_density"])

    # Difference is calculated as Load Density minus Invoice Density.
    data["ms_difference"] = fmt_number(ms_load - ms_inv) if ms_load is not None and ms_inv is not None else ""
    data["hsd_difference"] = fmt_number(hsd_load - hsd_inv) if hsd_load is not None and hsd_inv is not None else ""

    logo_file = request.files.get("logo")
    logo_bytes = None
    if logo_file and logo_file.filename:
        if not allowed_file(logo_file.filename):
            flash("Logo must be a PNG or JPG/JPEG image.")
            return redirect(url_for("index"))
        try:
            img = Image.open(logo_file.stream)
            img.verify()
            logo_file.stream.seek(0)
            logo_bytes = logo_file.read()
        except Exception:
            flash("The uploaded logo could not be read. Please choose a valid PNG or JPG image.")
            return redirect(url_for("index"))

    output = BytesIO()
    c = canvas.Canvas(output, pagesize=A4)
    page_w, page_h = A4
    left = 17 * mm
    right = page_w - 17 * mm
    y = page_h - 15 * mm

    # Logo/header area
    logo_x, logo_y, logo_w, logo_h = left, y - 29*mm, right-left, 27*mm
    c.setStrokeColor(colors.HexColor("#777777"))
    c.setLineWidth(0.7)
    if logo_bytes:
        try:
            c.drawImage(ImageReader(BytesIO(logo_bytes)), logo_x, logo_y,
                        width=logo_w, height=logo_h, preserveAspectRatio=True,
                        anchor="c", mask="auto")
        except Exception:
            c.setFillColor(colors.HexColor("#EEEEEE"))
            c.rect(logo_x, logo_y, logo_w, logo_h, fill=1, stroke=1)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 16)
            c.drawCentredString(page_w/2, logo_y + logo_h/2, "COMPANY LOGO")
    else:
        c.setFillColor(colors.HexColor("#EEEEEE"))
        c.rect(logo_x, logo_y, logo_w, logo_h, fill=1, stroke=1)
        c.setFillColor(colors.HexColor("#555555"))
        c.setFont("Helvetica", 15)
        c.drawCentredString(page_w/2, logo_y + logo_h/2, "UPLOAD COMPANY LOGO")

    y = logo_y - 8*mm
    # Date/day and quantities boxes
    box_w, box_h = 57*mm, 18*mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.8)
    c.rect(left, y-box_h, box_w, box_h)
    c.rect(right-box_w, y-box_h, box_w, box_h)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(left+4*mm, y-6*mm, f"Date: {data['date']}")
    c.drawString(left+4*mm, y-13*mm, f"Day: {data['day']}")
    c.drawString(right-box_w+4*mm, y-6*mm, f"MS Quantity: {data['ms_quantity']}")
    c.drawString(right-box_w+4*mm, y-13*mm, f"HSD Quantity: {data['hsd_quantity']}")

    y -= box_h + 10*mm
    # Lorry/driver details
    labels = [
        ("Tanker Lorry Number", "tanker_number"),
        ("Tanker Lorry Name", "tanker_name"),
        ("Driver Name", "driver_name"),
        ("Driver Number", "driver_number"),
        ("Invoice Number", "invoice_number"),
        ("Truck Depot Out-Time", "depot_out"),
        ("Truck Pump In-Time", "pump_in"),
        ("Truck Pump Out-Time", "pump_out"),
    ]
    label_x, value_x = left, left + 105*mm
    c.setFont("Helvetica", 10)
    for label, key in labels:
        c.drawString(label_x, y, label)
        c.drawString(left+82*mm, y, "->")
        c.drawString(value_x, y, data[key] or "-")
        y -= 8*mm

    y -= 2*mm
    c.setLineWidth(1.5)
    c.line(left, y, right, y)
    y -= 8*mm

    def density_section(title, inv, load, diff):
        nonlocal y
        c.setFont("Helvetica-Bold", 10)
        c.drawString(left, y, title)
        y -= 7*mm
        c.setFont("Helvetica", 10)
        rows = [
            ("Invoice Density", inv),
            ("Load Density", load),
            ("Difference Between Load and Invoice", diff),
        ]
        for label, value in rows:
            c.drawString(left+2*mm, y, label)
            c.drawString(left+115*mm, y, "->")
            c.drawString(left+128*mm, y, value or "-")
            y -= 7*mm
        y -= 2*mm
        c.setLineWidth(1.2)
        c.line(left, y, right, y)
        y -= 8*mm

    density_section("MS DENSITY", data["ms_invoice_density"], data["ms_load_density"], data["ms_difference"])
    density_section("HSD DENSITY", data["hsd_invoice_density"], data["hsd_load_density"], data["hsd_difference"])

    # Dip readings side by side
    mid = page_w / 2
    c.setLineWidth(1.2)
    c.line(mid, y+4*mm, mid, y-31*mm)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString((left+mid)/2, y, "MS")
    c.drawCentredString((mid+right)/2, y, "HSD")
    c.setLineWidth(0.6)
    c.line(left, y-3*mm, right, y-3*mm)
    c.setFont("Helvetica", 10)
    c.drawString(left+2*mm, y-11*mm, "Opening Dip  ->  " + (data["ms_opening_dip"] or "-"))
    c.drawString(left+2*mm, y-21*mm, "Closing Dip   ->  " + (data["ms_closing_dip"] or "-"))
    c.drawString(mid+4*mm, y-11*mm, "Opening Dip  ->  " + (data["hsd_opening_dip"] or "-"))
    c.drawString(mid+4*mm, y-21*mm, "Closing Dip   ->  " + (data["hsd_closing_dip"] or "-"))

    c.showPage()
    c.save()
    output.seek(0)
    filename = "tanker_record_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".pdf"
    return send_file(output, as_attachment=True, download_name=filename, mimetype="application/pdf")

@app.errorhandler(413)
def too_large(_error):
    flash("The uploaded logo is too large. Please use an image under 5 MB.")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
