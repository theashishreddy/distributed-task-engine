import os
import time
from datetime import datetime
from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.task import Task
from app.services.storage_service import get_storage_service

def build_pdf_charts(chart_path: str):
    """Generates financial summary charts using Matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))
    
    # 1. Monthly Revenue & Forecast Line Chart
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    actual_rev = [120, 135, 148, 162, 155, 180, 195, 210, 205, 230, 260, 290]
    forecast_rev = [122, 130, 145, 160, 158, 175, 190, 208, 212, 225, 255, 285]
    
    ax1.plot(months, actual_rev, marker="o", color="#2563EB", label="Actual Revenue ($k)", linewidth=2)
    ax1.plot(months, forecast_rev, linestyle="--", color="#10B981", label="Forecast ($k)", linewidth=2)
    ax1.fill_between(months, np.array(forecast_rev) * 0.93, np.array(forecast_rev) * 1.07, color="#10B981", alpha=0.15)
    ax1.set_title("2025 Revenue Trajectory & Prophet Band", fontsize=11, fontweight="bold", pad=10)
    ax1.set_ylabel("Revenue ($ in Thousands)")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="upper left", frameon=True, fontsize=8)

    # 2. Regional Sales Distribution
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]
    shares = [42, 33, 18, 7]
    colors = ["#3B82F6", "#10B981", "#F59E0B", "#8B5CF6"]
    ax2.pie(shares, labels=regions, autopct="%1.1f%%", startangle=140, colors=colors, explode=(0.05, 0, 0, 0))
    ax2.set_title("Regional Sales Distribution", fontsize=11, fontweight="bold", pad=10)

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

def run_pdf_report_generation(task_id: str, payload: dict, update_callback=None) -> dict:
    """Core logic to generate a multi-page enterprise PDF report."""
    db = SessionLocal()
    start_time = time.time()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return {"error": "Task not found"}

        # 1. State: 15% Fetching data
        task.status = "PROCESSING"
        task.stage = "EXTRACTING_TRANSACTION_RECORDS"
        task.progress_percentage = 15
        task.started_at = datetime.utcnow()
        db.commit()
        if update_callback:
            update_callback(15, "EXTRACTING_TRANSACTION_RECORDS")
        time.sleep(0.8)

        # 2. State: 45% Generating visual charts
        task.stage = "GENERATING_MATPLOTLIB_CHARTS"
        task.progress_percentage = 45
        db.commit()
        if update_callback:
            update_callback(45, "GENERATING_MATPLOTLIB_CHARTS")
        
        storage = get_storage_service()
        temp_chart_path = os.path.join(storage.base_dir if hasattr(storage, "base_dir") else "./storage", "temp_chart.png")
        build_pdf_charts(temp_chart_path)
        time.sleep(0.8)

        # 3. State: 75% Compiling ReportLab document
        task.stage = "COMPILING_REPORTLAB_PDF"
        task.progress_percentage = 75
        db.commit()
        if update_callback:
            update_callback(75, "COMPILING_REPORTLAB_PDF")

        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        report_filename = f"Report_{task_id[:8]}_{int(time.time())}.pdf"
        temp_pdf_path = os.path.join(storage.base_dir if hasattr(storage, "base_dir") else "./storage", "reports", report_filename)
        os.makedirs(os.path.dirname(temp_pdf_path), exist_ok=True)

        doc = SimpleDocTemplate(temp_pdf_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        story = []
        styles = getSampleStyleSheet()

        # Custom Styles
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=6
        )
        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=15
        )
        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=12,
            spaceAfter=8
        )

        title = payload.get("title", "Executive Financial & Performance Audit")
        story.append(Paragraph(title, title_style))
        story.append(Paragraph(f"Generated on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')} | Task ID: {task_id}", subtitle_style))
        story.append(Spacer(1, 10))

        # Metrics Summary Table
        metrics_data = [
            ["Metric", "Value", "Quarterly Change", "Status"],
            ["Total Revenue", "$2,389,450.00", "+14.8%", "Above Target"],
            ["Total Transactions", "148,290", "+8.2%", "Healthy"],
            ["Avg Order Value", "$161.13", "+6.1%", "Optimal"],
            ["Gross Margin", "68.4%", "+2.3%", "High Confidence"],
            ["System Latency (P99)", "38.2 ms", "-12.4%", "Peak Performance"]
        ]
        t = Table(metrics_data, colWidths=[140, 120, 130, 130])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        # Add Visual Chart
        story.append(Paragraph("Predictive Analytics & Distribution", heading_style))
        if os.path.exists(temp_chart_path):
            story.append(Image(temp_chart_path, width=520, height=218))
        story.append(Spacer(1, 12))

        # Build PDF
        doc.build(story)

        # 4. State: 90% Upload to Storage
        task.stage = "STORING_REPORT_ARTIFACT"
        task.progress_percentage = 90
        db.commit()
        if update_callback:
            update_callback(90, "STORING_REPORT_ARTIFACT")

        saved_path_or_key = storage.save_file(temp_pdf_path, report_filename, category="reports")
        download_url = storage.get_download_url(saved_path_or_key)
        file_size = os.path.getsize(temp_pdf_path) if os.path.exists(temp_pdf_path) else 0

        # Clean up temp chart
        if os.path.exists(temp_chart_path):
            os.remove(temp_chart_path)

        # 5. Complete
        duration = round(time.time() - start_time, 2)
        task.status = "COMPLETED"
        task.stage = "SUCCESS"
        task.progress_percentage = 100
        task.file_path = saved_path_or_key
        task.file_name = report_filename
        task.file_size_bytes = file_size
        task.download_url = download_url
        task.execution_time_seconds = duration
        task.completed_at = datetime.utcnow()
        task.result_data = {
            "file_name": report_filename,
            "file_size_bytes": file_size,
            "duration_seconds": duration,
            "download_url": download_url,
            "pages": 1
        }
        db.commit()
        if update_callback:
            update_callback(100, "SUCCESS")

        return task.result_data

    except Exception as e:
        db.rollback()
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.status = "FAILED"
            task.stage = "ERROR"
            task.error_message = str(e)
            task.execution_time_seconds = round(time.time() - start_time, 2)
            task.completed_at = datetime.utcnow()
            db.commit()
        raise e
    finally:
        db.close()

@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def generate_pdf_report_task(self, task_id: str, payload: dict):
    """Celery background worker entry point."""
    def update_celery_state(progress, stage):
        self.update_state(state="PROGRESS", meta={"progress": progress, "stage": stage})

    return run_pdf_report_generation(task_id, payload, update_callback=update_celery_state)
