// Dashboard Chart Engine using ApexCharts

document.addEventListener("DOMContentLoaded", () => {
    // Check if we have chart container elements on the current page
    const hasDashboard = document.getElementById("overall-risk-chart") !== null;
    const hasAttendancePage = document.getElementById("detailed-attendance-chart") !== null;
    const hasAcademicsPage = document.getElementById("grade-distribution-chart") !== null;
    
    // Fetch stats and initialize relevant page charts
    fetch("/api/stats")
        .then(response => response.json())
        .then(data => {
            // Proactively update telemetry cards if they exist on the page
            updateTelemetryCards(data);

            if (hasDashboard) {
                initDashboardCharts(data);
            }
            if (hasAttendancePage) {
                initAttendancePageCharts(data);
            }
            if (hasAcademicsPage) {
                initAcademicsPageCharts(data);
            }
        })
        .catch(err => console.error("Error loading dashboard metrics:", err));
});

// Helper to update telemetry text numbers
function updateTelemetryCards(data) {
    const totalEl = document.getElementById("telemetry-total-students");
    const attEl = document.getElementById("telemetry-avg-attendance");
    const gradeEl = document.getElementById("telemetry-avg-grade");
    const riskEl = document.getElementById("telemetry-at-risk-count");
    
    if (totalEl) totalEl.innerText = data.total_students || "0";
    if (attEl) attEl.innerText = data.avg_attendance ? `${data.avg_attendance.toFixed(1)}%` : "0%";
    if (gradeEl) {
        // Average exam score to Letter grade
        const avgSemester = data.avg_semester || 0;
        let gradeLetter = "F";
        if (avgSemester >= 85) gradeLetter = "A";
        else if (avgSemester >= 70) gradeLetter = "B";
        else if (avgSemester >= 55) gradeLetter = "C";
        else if (avgSemester >= 40) gradeLetter = "D";
        
        gradeEl.innerText = `${gradeLetter} (${avgSemester.toFixed(1)}%)`;
    }
    if (riskEl) riskEl.innerText = data.at_risk_count || "0";
}

// 1. Dashboard (Main Overview) Charts
function initDashboardCharts(data) {
    // Common chart options
    const chartTheme = {
        mode: 'dark',
        monochrome: {
            enabled: false
        }
    };
    
    // Risk Donut Chart
    const riskCategories = Object.keys(data.risk_distribution);
    const riskValues = Object.values(data.risk_distribution);
    
    const riskOptions = {
        chart: {
            type: 'donut',
            height: 320,
            background: 'transparent'
        },
        theme: chartTheme,
        colors: ['#10b981', '#38bdf8', '#f59e0b', '#ef4444'], // Excellent (green), Good (blue), Average (orange), At Risk (red)
        series: riskValues,
        labels: riskCategories,
        stroke: {
            show: true,
            colors: ['#161e31'],
            width: 2
        },
        legend: {
            position: 'bottom',
            labels: {
                colors: '#94a3b8'
            }
        },
        dataLabels: {
            enabled: true,
            formatter: function (val) {
                return val.toFixed(0) + "%"
            }
        },
        plotOptions: {
            pie: {
                donut: {
                    size: '70%',
                    labels: {
                        show: true,
                        total: {
                            show: true,
                            label: 'Total Students',
                            color: '#94a3b8',
                            formatter: function (w) {
                                return data.total_students
                            }
                        },
                        value: {
                            color: '#f8fafc',
                            fontWeight: 'bold'
                        }
                    }
                }
            }
        }
    };
    
    const riskChart = new ApexCharts(document.getElementById("overall-risk-chart"), riskOptions);
    riskChart.render();
    
    // Department Average OPI Bar Chart
    const deptNames = data.department_analysis.map(d => d.department);
    const deptOpis = data.department_analysis.map(d => parseFloat(d.avg_opi.toFixed(1)));
    const deptAttendance = data.department_analysis.map(d => parseFloat(d.avg_attendance.toFixed(1)));
    
    const deptOptions = {
        chart: {
            type: 'bar',
            height: 320,
            background: 'transparent',
            toolbar: { show: false }
        },
        theme: chartTheme,
        colors: ['#6366f1', '#06b6d4'],
        series: [
            { name: 'Average OPI', data: deptOpis },
            { name: 'Average Attendance (%)', data: deptAttendance }
        ],
        plotOptions: {
            bar: {
                horizontal: false,
                columnWidth: '55%',
                borderRadius: 4
            }
        },
        dataLabels: { enabled: false },
        stroke: {
            show: true,
            width: 2,
            colors: ['transparent']
        },
        xaxis: {
            categories: deptNames,
            labels: { style: { colors: '#94a3b8' } }
        },
        yaxis: {
            title: { text: 'Score / Percentage', style: { color: '#94a3b8' } },
            labels: { style: { colors: '#94a3b8' } },
            max: 100
        },
        grid: {
            borderColor: 'rgba(255,255,255,0.08)'
        },
        legend: {
            labels: { colors: '#94a3b8' }
        }
    };
    
    const deptChart = new ApexCharts(document.getElementById("dept-opi-chart"), deptOptions);
    deptChart.render();

    // Radar Chart: Behavioral Performance Radar
    const radarOptions = {
        chart: {
            type: 'radar',
            height: 320,
            background: 'transparent',
            toolbar: { show: false }
        },
        theme: chartTheme,
        colors: ['#00f2fe'],
        series: [{
            name: 'System Average',
            data: [
                data.avg_attendance.toFixed(1),
                data.avg_assignment.toFixed(1),
                data.avg_internals.toFixed(1),
                (data.avg_study_hours / 30.0 * 100).toFixed(1), // Normalized study hours
                data.avg_semester.toFixed(1)
            ]
        }],
        labels: ['Attendance %', 'Assignments %', 'Internal Marks %', 'Normalized Study Hours %', 'Semester Score %'],
        xaxis: {
            labels: {
                style: {
                    colors: ['#94a3b8', '#94a3b8', '#94a3b8', '#94a3b8', '#94a3b8'],
                    fontSize: '11px'
                }
            }
        },
        plotOptions: {
            radar: {
                polygons: {
                    strokeColors: 'rgba(255,255,255,0.08)',
                    connectorColors: 'rgba(255,255,255,0.08)',
                    fill: {
                        colors: ['rgba(255,255,255,0.01)', 'rgba(255,255,255,0.02)']
                    }
                }
            }
        },
        markers: {
            size: 4,
            colors: ['#00f2fe'],
            strokeColor: '#161e31',
            strokeWidth: 2
        },
        yaxis: {
            max: 100,
            tickAmount: 5,
            labels: { style: { colors: '#94a3b8' } }
        }
    };

    const radarChart = new ApexCharts(document.getElementById("metrics-radar-chart"), radarOptions);
    radarChart.render();
}

// 2. Attendance Page Charts
function initAttendancePageCharts(data) {
    const chartTheme = { mode: 'dark' };
    
    // Sort departments by attendance
    const deptNames = data.department_analysis.map(d => d.department);
    const deptAttendance = data.department_analysis.map(d => parseFloat(d.avg_attendance.toFixed(1)));
    
    const attOptions = {
        chart: {
            type: 'bar',
            height: 350,
            background: 'transparent',
            toolbar: { show: false }
        },
        theme: chartTheme,
        colors: ['#38bdf8'],
        series: [{
            name: 'Average Attendance',
            data: deptAttendance
        }],
        plotOptions: {
            bar: {
                horizontal: true,
                borderRadius: 4
            }
        },
        xaxis: {
            categories: deptNames,
            labels: { style: { colors: '#94a3b8' } },
            max: 100
        },
        yaxis: {
            labels: { style: { colors: '#94a3b8' } }
        },
        grid: {
            borderColor: 'rgba(255,255,255,0.08)'
        }
    };
    
    const attChart = new ApexCharts(document.getElementById("detailed-attendance-chart"), attOptions);
    attChart.render();
}

// 3. Academic & Grades Page Charts
function initAcademicsPageCharts(data) {
    const chartTheme = { mode: 'dark' };
    
    // Grade Distribution Histogram Bar
    const grades = Object.keys(data.grade_distribution);
    const counts = Object.values(data.grade_distribution);
    
    const gradeOptions = {
        chart: {
            type: 'bar',
            height: 350,
            background: 'transparent',
            toolbar: { show: false }
        },
        theme: chartTheme,
        colors: ['#a855f7'],
        series: [{
            name: 'Number of Students',
            data: counts
        }],
        plotOptions: {
            bar: {
                columnWidth: '60%',
                borderRadius: 4
            }
        },
        xaxis: {
            categories: grades,
            title: { text: 'Final Letter Grade', style: { color: '#94a3b8' } },
            labels: { style: { colors: '#94a3b8' } }
        },
        yaxis: {
            title: { text: 'Student Count', style: { color: '#94a3b8' } },
            labels: { style: { colors: '#94a3b8' } }
        },
        grid: {
            borderColor: 'rgba(255,255,255,0.08)'
        }
    };
    
    const gradeChart = new ApexCharts(document.getElementById("grade-distribution-chart"), gradeOptions);
    gradeChart.render();
}
