import pandas as pd
import numpy as np

def calculate_opi(attendance, assignment, academic):
    """
    OPI = (0.3 * Attendance) + (0.3 * Assignment) + (0.4 * Academic)
    All inputs should be on a 0-100 scale.
    """
    return (0.3 * attendance) + (0.3 * assignment) + (0.4 * academic)

def calculate_productivity(attendance, assignment, participation, study_hours):
    """
    Productivity Score combines behavioral metrics.
    Study hours are normalized assuming 30 hours/week is the maximum (100%).
    """
    norm_study_hours = min(100.0, (study_hours / 30.0) * 100.0)
    return (0.25 * attendance) + (0.25 * assignment) + (0.2 * participation) + (0.3 * norm_study_hours)

def calculate_engagement(attendance, assignment, participation):
    """
    Engagement Score measures active participation and attendance.
    """
    return (0.3 * attendance) + (0.3 * assignment) + (0.4 * participation)

def get_performance_insights(df):
    """
    Performs data analysis on student dataframe and returns key statistics
    """
    if df.empty:
        return {}
        
    # Standardize column casing (database lowercase dicts vs. CSV CamelCase)
    rename_map = {
        "attendance_percentage": "Attendance_Percentage",
        "assignment_score": "Assignment_Score",
        "internal_marks": "Internal_Marks",
        "semester_marks": "Semester_Marks",
        "study_hours": "Study_Hours",
        "participation_score": "Participation_Score",
        "risk_level": "Risk_Level",
        "final_grade": "Final_Grade",
        "student_id": "Student_ID",
        "department": "Department",
        "year": "Year"
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
        
    stats = {
        "total_students": int(len(df)),
        "avg_attendance": float(df["Attendance_Percentage"].mean()),
        "avg_assignment": float(df["Assignment_Score"].mean()),
        "avg_internals": float(df["Internal_Marks"].mean()),
        "avg_semester": float(df["Semester_Marks"].mean()),
        "avg_study_hours": float(df["Study_Hours"].mean()),
        "avg_opi": float(df["opi"].mean() if "opi" in df else 0.0)
    }
    
    # Risk Counts
    risk_counts = df["Risk_Level"].value_counts().to_dict()
    for cat in ["Excellent", "Good", "Average", "At Risk"]:
        if cat not in risk_counts:
            risk_counts[cat] = 0
    stats["risk_distribution"] = {cat: int(count) for cat, count in risk_counts.items()}
    
    # Grade Counts
    grade_counts = df["Final_Grade"].value_counts().to_dict()
    for grade in ["A", "B", "C", "D", "F"]:
        if grade not in grade_counts:
            grade_counts[grade] = 0
    stats["grade_distribution"] = {g: int(count) for g, count in grade_counts.items()}
    
    # Department Breakdown
    dept_groups = df.groupby("Department").agg({
        "Student_ID": "count",
        "Attendance_Percentage": "mean",
        "Semester_Marks": "mean",
        "opi": "mean"
    }).rename(columns={"Student_ID": "count"})
    
    stats["department_analysis"] = []
    for dept, row in dept_groups.iterrows():
        stats["department_analysis"].append({
            "department": dept,
            "count": int(row["count"]),
            "avg_attendance": float(row["Attendance_Percentage"]),
            "avg_semester": float(row["Semester_Marks"]),
            "avg_opi": float(row["opi"])
        })
        
    # Correlations
    numeric_cols = ["Attendance_Percentage", "Assignment_Score", "Internal_Marks", 
                    "Semester_Marks", "Study_Hours", "Participation_Score"]
    corr_matrix = df[numeric_cols].corr().to_dict()
    stats["correlations"] = corr_matrix
    
    return stats
