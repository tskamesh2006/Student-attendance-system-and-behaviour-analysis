import os
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from io import BytesIO
import pandas as pd

from .models import db, Student, User
from .analytics import calculate_opi, calculate_productivity, calculate_engagement, get_performance_insights
from .ml_model import predict_single, marks_to_grade

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

main_bp = Blueprint("main", __name__)

# Helper to check if educator is authenticated
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access the system.", "warning")
            return redirect(url_for("main.login"))
        return f(*args, **kwargs)
    return decorated_function

# ====================
# AUTHENTICATION ROUTES
# ====================

@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))
        
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["user_role"] = user.role
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(url_for("main.dashboard"))
        else:
            flash("Invalid username or password.", "danger")
            
    return render_template("login.html")

@main_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.login"))

# ====================
# CORE WEB VIEWS
# ====================

@main_bp.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html")

@main_bp.route("/students", methods=["GET", "POST"])
@login_required
def students():
    if request.method == "POST":
        # Create a new student (manual registration)
        try:
            student_id = request.form.get("student_id").strip().upper()
            name = request.form.get("name").strip()
            department = request.form.get("department")
            year = int(request.form.get("year"))
            
            attendance = float(request.form.get("attendance"))
            assignment = float(request.form.get("assignment"))
            internals = float(request.form.get("internals"))
            semester = float(request.form.get("semester"))
            study_hours = float(request.form.get("study_hours"))
            participation = float(request.form.get("participation"))
            
            # Recalculate metrics
            opi_val = calculate_opi(attendance, assignment, semester)
            prod_val = calculate_productivity(attendance, assignment, participation, study_hours)
            eng_val = calculate_engagement(attendance, assignment, participation)
            
            # Determine grade and risk level using simple business logic or run prediction
            grade = marks_to_grade(semester)
            
            if attendance < 75 or semester < 45 or opi_val < 50:
                risk = "At Risk"
            elif opi_val >= 82:
                risk = "Excellent"
            elif opi_val >= 65:
                risk = "Good"
            else:
                risk = "Average"
                
            # Check if student ID already exists
            existing = Student.query.filter_by(student_id=student_id).first()
            if existing:
                flash(f"Student ID {student_id} already exists.", "danger")
                return redirect(url_for("main.students"))
                
            new_student = Student(
                student_id=student_id,
                name=name,
                department=department,
                year=year,
                attendance_percentage=attendance,
                assignment_score=assignment,
                internal_marks=internals,
                semester_marks=semester,
                study_hours=study_hours,
                participation_score=participation,
                final_grade=grade,
                risk_level=risk,
                opi=opi_val,
                productivity_score=prod_val,
                engagement_score=eng_val
            )
            db.session.add(new_student)
            db.session.commit()
            flash(f"Student {name} registered successfully!", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error registering student: {str(e)}", "danger")
            
        return redirect(url_for("main.students"))
        
    # GET details
    dept_filter = request.args.get("department", "")
    risk_filter = request.args.get("risk", "")
    search_q = request.args.get("search", "")
    
    query = Student.query
    if dept_filter:
        query = query.filter(Student.department == dept_filter)
    if risk_filter:
        query = query.filter(Student.risk_level == risk_filter)
    if search_q:
        query = query.filter((Student.name.like(f"%{search_q}%")) | (Student.student_id.like(f"%{search_q}%")))
        
    students_list = query.order_by(Student.student_id).all()
    departments = db.session.query(Student.department).distinct().all()
    departments = [d[0] for d in departments]
    
    return render_template("students.html", 
                           students=students_list, 
                           departments=departments,
                           selected_dept=dept_filter,
                           selected_risk=risk_filter,
                           search=search_q)

@main_bp.route("/students/delete/<int:id>", methods=["POST"])
@login_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    try:
        db.session.delete(student)
        db.session.commit()
        flash(f"Student {student.name} deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting student: {str(e)}", "danger")
    return redirect(url_for("main.students"))

@main_bp.route("/attendance")
@login_required
def attendance():
    return render_template("attendance.html")

@main_bp.route("/assignments")
@login_required
def assignments():
    return render_template("assignments.html")

@main_bp.route("/academics")
@login_required
def academics():
    return render_template("academics.html")

@main_bp.route("/predictions")
@login_required
def predictions():
    return render_template("predictions.html")

@main_bp.route("/rankings")
@login_required
def rankings():
    # Calculate top & bottom performers for quick tables
    top_performers = Student.query.order_by(Student.opi.desc()).limit(10).all()
    bottom_performers = Student.query.order_by(Student.opi.asc()).limit(10).all()
    return render_template("rankings.html", top_performers=top_performers, bottom_performers=bottom_performers)

@main_bp.route("/reports")
@login_required
def reports():
    return render_template("reports.html")

# ====================
# JSON API ENDPOINTS FOR CHARTS & DATA
# ====================

@main_bp.route("/api/students")
@login_required
def api_students():
    dept_filter = request.args.get("department", "")
    risk_filter = request.args.get("risk", "")
    query = Student.query
    if dept_filter:
        query = query.filter(Student.department == dept_filter)
    if risk_filter:
        query = query.filter(Student.risk_level == risk_filter)
    
    students_list = query.order_by(Student.student_id).all()
    return jsonify([s.to_dict() for s in students_list])

@main_bp.route("/api/stats")
@login_required
def api_stats():
    students_query = Student.query.all()
    df = pd.DataFrame([s.to_dict() for s in students_query])
    
    if df.empty:
        return jsonify({
            "total_students": 0, "avg_attendance": 0, "avg_assignment": 0,
            "avg_internals": 0, "avg_semester": 0, "avg_study_hours": 0,
            "avg_opi": 0, "at_risk_count": 0, "model_accuracy": 0.0
        })
        
    stats = get_performance_insights(df)
    
    # Read ML metrics
    metrics_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models", "metrics.json")
    model_accuracy = 0.0
    model_r2 = 0.0
    if os.path.exists(metrics_path):
        with open(metrics_path, "r") as f:
            m = json.load(f)
            model_accuracy = m["classifier"]["accuracy"]
            model_r2 = m["regressor"]["r2"]
            
    stats["model_accuracy"] = round(model_accuracy * 100, 1)
    stats["model_r2"] = round(model_r2, 3)
    stats["at_risk_count"] = stats["risk_distribution"].get("At Risk", 0)
    
    return jsonify(stats)

@main_bp.route("/api/predict", methods=["POST", "GET"])
@login_required
def api_predict():
    if request.method == "POST":
        try:
            data = request.get_json()
            attendance = float(data.get("attendance"))
            assignment = float(data.get("assignment"))
            internals = float(data.get("internals"))
            study_hours = float(data.get("study_hours"))
            participation = float(data.get("participation"))
        except Exception as e:
            return jsonify({"error": f"Invalid input parameters: {str(e)}"}), 400
    else: # GET
        try:
            attendance = float(request.args.get("attendance", 80))
            assignment = float(request.args.get("assignment", 80))
            internals = float(request.args.get("internals", 70))
            study_hours = float(request.args.get("study_hours", 12))
            participation = float(request.args.get("participation", 70))
        except Exception as e:
            return jsonify({"error": f"Invalid query parameters: {str(e)}"}), 400
            
    models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
    prediction = predict_single(attendance, assignment, internals, study_hours, participation, models_dir=models_dir)
    return jsonify(prediction)

# ====================
# REPORT GENERATION & DOWNLOADS
# ====================

@main_bp.route("/reports/download/<format_type>")
@login_required
def download_report(format_type):
    students_query = Student.query.all()
    df = pd.DataFrame([s.to_dict() for s in students_query])
    
    if df.empty:
        flash("No data available to export.", "warning")
        return redirect(url_for("main.reports"))
        
    if format_type == "csv":
        output = BytesIO()
        df.to_csv(output, index=False)
        output.seek(0)
        return send_file(output, 
                         mimetype="text/csv", 
                         as_attachment=True, 
                         download_name="student_performance_report.csv")
                         
    elif format_type == "excel":
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            # Sheet 1: Master records
            df.to_excel(writer, sheet_name="All Students", index=False)
            
            # Sheet 2: At Risk
            at_risk_df = df[df["risk_level"] == "At Risk"]
            at_risk_df.to_excel(writer, sheet_name="At Risk Students", index=False)
            
            # Sheet 3: Summary stats
            stats = get_performance_insights(df)
            summary_items = [
                ("Total Students", stats["total_students"]),
                ("Average Attendance (%)", round(stats["avg_attendance"], 2)),
                ("Average Assignment Score (%)", round(stats["avg_assignment"], 2)),
                ("Average Internal Marks (%)", round(stats["avg_internals"], 2)),
                ("Average Semester Marks (%)", round(stats["avg_semester"], 2)),
                ("Average Study Hours", round(stats["avg_study_hours"], 2)),
                ("Average OPI", round(stats["avg_opi"], 2)),
                ("At-Risk Student Count", stats["risk_distribution"].get("At Risk", 0))
            ]
            summary_df = pd.DataFrame(summary_items, columns=["Metric", "Value"])
            summary_df.to_excel(writer, sheet_name="Summary Dashboard", index=False)
            
        output.seek(0)
        return send_file(output, 
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
                         as_attachment=True, 
                         download_name="student_performance_report.xlsx")
                         
    elif format_type == "pdf":
        # Generate styled ReportLab PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=letter, 
            rightMargin=0.75*inch, 
            leftMargin=0.75*inch, 
            topMargin=0.75*inch, 
            bottomMargin=0.75*inch
        )
        
        styles = getSampleStyleSheet()
        
        # Define Custom Styles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#161e31"),
            spaceAfter=20,
            alignment=1 # Center
        )
        
        section_style = ParagraphStyle(
            "SectionHeader",
            parent=styles["Heading2"],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#4facfe"),
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )
        
        body_style = ParagraphStyle(
            "BodyTextCustom",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#333333"),
            spaceAfter=8
        )
        
        bullet_style = ParagraphStyle(
            "BulletCustom",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#333333"),
            leftIndent=15,
            firstLineIndent=-10,
            spaceAfter=6
        )
        
        story = []
        
        # Cover/Header
        story.append(Paragraph("STUDENT PERFORMANCE ANALYTICS REPORT", title_style))
        story.append(Paragraph("<b>Educational Institution Analytics Portal - Executive Summary</b>", ParagraphStyle("Sub", parent=body_style, alignment=1, fontSize=12)))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph("<font color='#888888'>Generated on: 2026-06-10 | Target Domain: Academic Analytics</font>", ParagraphStyle("Date", parent=body_style, alignment=1)))
        story.append(Spacer(1, 0.4*inch))
        
        # 1. Summary Statistics Table
        story.append(Paragraph("1. Executive Summary Telemetry", section_style))
        
        stats = get_performance_insights(df)
        summary_data = [
            [Paragraph("<b>Metric</b>", body_style), Paragraph("<b>Value</b>", body_style)],
            ["Total Registered Students", str(stats["total_students"])],
            ["Average Attendance Rate", f"{stats['avg_attendance']:.2f}%"],
            ["Average Assignment Score", f"{stats['avg_assignment']:.2f}%"],
            ["Average Examination Marks (Semester)", f"{stats['avg_semester']:.2f}%"],
            ["Average Weekly Study Hours", f"{stats['avg_study_hours']:.2f} hrs"],
            ["Average Overall Performance Index (OPI)", f"{stats['avg_opi']:.2f}"],
            ["At-Risk Students Count", f"<b>{stats['risk_distribution'].get('At Risk', 0)}</b>"]
        ]
        
        summary_table = Table(summary_data, colWidths=[4.0*inch, 2.5*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f2f4f8")),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.3*inch))
        
        # 2. Risk Evaluation
        story.append(Paragraph("2. At-Risk Student Directory", section_style))
        story.append(Paragraph("The following students have been flagged by the system as <b>At Risk</b> due to attendance falling below 75%, exam scores below 45%, or OPI index below 50. These students require proactive academic guidance.", body_style))
        story.append(Spacer(1, 0.1*inch))
        
        at_risk_list = df[df["risk_level"] == "At Risk"]
        if not at_risk_list.empty:
            risk_table_headers = [
                Paragraph("<b>ID</b>", body_style),
                Paragraph("<b>Name</b>", body_style),
                Paragraph("<b>Department</b>", body_style),
                Paragraph("<b>Attendance</b>", body_style),
                Paragraph("<b>Exam Marks</b>", body_style),
                Paragraph("<b>OPI</b>", body_style)
            ]
            risk_table_data = [risk_table_headers]
            for _, r in at_risk_list.iterrows():
                risk_table_data.append([
                    r["student_id"],
                    r["name"],
                    r["department"],
                    f"{r['attendance_percentage']}%",
                    f"{r['semester_marks']}%",
                    f"{r['opi']:.2f}"
                ])
                
            risk_table = Table(risk_table_data, colWidths=[1.0*inch, 1.8*inch, 1.7*inch, 1.0*inch, 1.0*inch, 1.0*inch])
            risk_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f9e2e2")),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e5b3b3")),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            story.append(risk_table)
        else:
            story.append(Paragraph("<i>No students currently meet the at-risk criteria. Excellent work!</i>", body_style))
            
        story.append(Spacer(1, 0.3*inch))
        
        # 3. Actionable Suggestions
        story.append(Paragraph("3. Academic Support Recommendations", section_style))
        story.append(Paragraph("• <b>Proactive Remedial Classes</b>: Arrange special tutorial classes in subjects where average semester marks are below 55%.", bullet_style))
        story.append(Paragraph("• <b>Attendance Interventions</b>: For students with attendance below 75%, issue automated email notifications and set up counsel sessions with department mentors.", bullet_style))
        story.append(Paragraph("• <b>Assignment Extension Plans</b>: Provide assignment re-submissions and targeted exercises to help low assignment scorers catch up with assignments.", bullet_style))
        story.append(Paragraph("• <b>Productivity Incentives</b>: Conduct study groups and peer tutoring circles to encourage students to boost their self-study hours.", bullet_style))
        
        doc.build(story)
        buffer.seek(0)
        return send_file(buffer, 
                         mimetype="application/pdf", 
                         as_attachment=True, 
                         download_name="student_performance_analytics_report.pdf")

    else:
        return jsonify({"error": "Unsupported download format"}), 400
