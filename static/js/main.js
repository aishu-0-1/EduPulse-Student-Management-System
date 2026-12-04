/* ==========================================================================
   EduPulse Student Management System - Interactive Frontend Scripts
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initDynamicGreeting();
  initTopbarDropdowns();
  initSidebarDrawer();
  initToasts();
  initModals();
  initDashboardCharts();
  initStudentDirectory();
  initAttendanceControls();
  initMarksControls();
});

/* ---------- Dynamic Time-Based Greeting ---------- */
function initDynamicGreeting() {
  const el = document.getElementById("dynamicGreeting");
  if (!el) return;
  const hr = new Date().getHours();
  if (hr < 12) el.textContent = "Good morning";
  else if (hr < 17) el.textContent = "Good afternoon";
  else el.textContent = "Good evening";
}

/* ---------- Topbar Notifications & Profile Dropdowns ---------- */
function initTopbarDropdowns() {
  const toggles = document.querySelectorAll("[data-dropdown-toggle]");
  const panels = document.querySelectorAll(".dropdown-panel");

  const closeAll = () => {
    panels.forEach((p) => p.classList.remove("open"));
  };

  toggles.forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const targetId = btn.dataset.dropdownToggle;
      const target = document.getElementById(targetId);
      if (!target) return;
      const wasOpen = target.classList.contains("open");
      closeAll();
      if (!wasOpen) target.classList.add("open");
    });
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".topbar-dropdown-wrap")) {
      closeAll();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeAll();
  });
}

/* ---------- Theme Switcher (Navy-White-Purple Light / Midnight Dark) ---------- */
function initThemeToggle() {
  const buttons = document.querySelectorAll("[data-theme-toggle]");
  const sunSvg = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>`;
  const moonSvg = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;

  const syncButtons = () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    buttons.forEach((btn) => {
      const iconEl = btn.querySelector(".theme-icon");
      const labelEl = btn.querySelector(".theme-label");
      if (iconEl) iconEl.innerHTML = isDark ? sunSvg : moonSvg;
      if (labelEl) labelEl.textContent = isDark ? "Light Mode" : "Dark Mode";
    });
  };

  syncButtons();

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("edupulse_theme_v2", next);
      syncButtons();
      initDashboardCharts();
    });
  });
}

/* ---------- Sidebar Drawer (Mobile) ---------- */
function initSidebarDrawer() {
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const toggleBtn = document.getElementById("mobileMenuBtn");

  if (!sidebar || !toggleBtn) return;

  const closeDrawer = () => {
    sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("show");
  };

  toggleBtn.addEventListener("click", () => {
    sidebar.classList.toggle("open");
    if (backdrop) backdrop.classList.toggle("show");
  });

  if (backdrop) {
    backdrop.addEventListener("click", closeDrawer);
  }
}

/* ---------- Toast Auto-Dismiss ---------- */
function initToasts() {
  const toasts = document.querySelectorAll(".toast");
  toasts.forEach((toast, idx) => {
    const closeBtn = toast.querySelector(".toast-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => toast.remove());
    }
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(16px)";
      toast.style.transition = "all 0.25s ease";
      setTimeout(() => toast.remove(), 260);
    }, 4500 + idx * 500);
  });
}

/* ---------- Generic Modal Manager ---------- */
function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) {
    modal.classList.add("open");
    document.body.style.overflow = "hidden";
  }
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) {
    modal.classList.remove("open");
    document.body.style.overflow = "";
  }
}

function initModals() {
  document.querySelectorAll("[data-open-modal]").forEach((btn) => {
    btn.addEventListener("click", () => openModal(btn.dataset.openModal));
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        backdrop.classList.remove("open");
        document.body.style.overflow = "";
      }
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal-backdrop.open").forEach((m) => {
        m.classList.remove("open");
      });
      document.body.style.overflow = "";
    }
  });
}

/* ---------- Demo Credentials Helper (Login Page) ---------- */
window.fillDemoCredentials = function (email, password) {
  const emailInput = document.getElementById("loginEmail");
  const pwInput = document.getElementById("loginPassword");
  if (emailInput && pwInput) {
    emailInput.value = email;
    pwInput.value = password;
    emailInput.focus();
  }
};

/* ---------- Admin Dashboard SVG Charts ---------- */
function initDashboardCharts() {
  const payloadEl = document.getElementById("dashboardChartData");
  if (!payloadEl) return;

  let data;
  try {
    data = JSON.parse(payloadEl.textContent);
  } catch (err) {
    return;
  }

  renderAttendanceDonut("attendanceDonutChart", data.attendance);
  renderGradeBarChart("gradeBarChart", data.grades);
}

function renderAttendanceDonut(containerId, att) {
  const container = document.getElementById(containerId);
  if (!container || !att) return;

  const present = att.present || 0;
  const late = att.late || 0;
  const absent = att.absent || 0;
  const total = present + late + absent;

  if (total === 0) {
    container.innerHTML = `<div class="empty-state"><p>No attendance records yet.</p></div>`;
    return;
  }

  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const segments = [
    { label: "Present", value: present, color: "#10b981" },
    { label: "Late", value: late, color: "#f59e0b" },
    { label: "Absent", value: absent, color: "#ef4444" },
  ];

  let offset = 0;
  const circles = segments
    .map((seg) => {
      const frac = seg.value / total;
      const dash = frac * circumference;
      const circle = `<circle cx="85" cy="85" r="${radius}" fill="transparent"
        stroke="${seg.color}" stroke-width="20"
        stroke-dasharray="${dash} ${circumference - dash}"
        stroke-dashoffset="${-offset}"
        transform="rotate(-90 85 85)"></circle>`;
      offset += dash;
      return circle;
    })
    .join("");

  const presentRate = Math.round(((present + 0.5 * late) / total) * 100);

  const legend = segments
    .map((seg) => {
      const pct = Math.round((seg.value / total) * 100);
      return `
        <div class="legend-item">
          <span class="legend-dot" style="background:${seg.color}"></span>
          <span><strong>${seg.label}</strong>: ${seg.value} (${pct}%)</span>
        </div>`;
    })
    .join("");

  const styles = getComputedStyle(document.documentElement);
  const trackColor = styles.getPropertyValue("--chart-track").trim() || "#e2e8f0";
  const textColor = styles.getPropertyValue("--chart-text").trim() || "#0f172a";
  const subColor = styles.getPropertyValue("--chart-sub").trim() || "#64748b";

  container.innerHTML = `
    <svg width="170" height="170" viewBox="0 0 170 170" aria-label="Attendance Breakdown">
      <circle cx="85" cy="85" r="${radius}" fill="transparent" stroke="${trackColor}" stroke-width="20"></circle>
      ${circles}
      <text x="85" y="82" text-anchor="middle" font-size="22" font-weight="800" fill="${textColor}">${presentRate}%</text>
      <text x="85" y="101" text-anchor="middle" font-size="11" font-weight="600" fill="${subColor}">Attendance</text>
    </svg>
    <div class="chart-legend">${legend}</div>
  `;
}

function renderGradeBarChart(containerId, grades) {
  const container = document.getElementById(containerId);
  if (!container || !grades) return;

  const styles = getComputedStyle(document.documentElement);
  const trackColor = styles.getPropertyValue("--chart-track").trim() || "#f1f5f9";
  const textColor = styles.getPropertyValue("--chart-text").trim() || "#334155";
  const subColor = styles.getPropertyValue("--chart-sub").trim() || "#475569";

  const keys = ["A+", "A", "B+", "B", "C", "D", "F"];
  const colors = {
    "A+": "#059669",
    A: "#10b981",
    "B+": "#6d28d9",
    B: "#7c3aed",
    C: "#1e3a8a",
    D: "#d97706",
    F: "#dc2626",
  };
  const values = keys.map((k) => grades[k] || 0);
  const maxVal = Math.max(...values, 1);

  const barWidth = 34;
  const gap = 18;
  const chartHeight = 154;
  const width = keys.length * (barWidth + gap) + 20;

  const bars = keys
    .map((key, idx) => {
      const val = grades[key] || 0;
      const h = Math.round((val / maxVal) * (chartHeight - 38));
      const x = 14 + idx * (barWidth + gap);
      const y = chartHeight - 24 - h;
      return `
        <g>
          <rect x="${x}" y="14" width="${barWidth}" height="${chartHeight - 38}" rx="7" fill="${trackColor}"></rect>
          <rect x="${x}" y="${y}" width="${barWidth}" height="${h}" rx="7" fill="${colors[key]}"></rect>
          <text x="${x + barWidth / 2}" y="${y - 5}" text-anchor="middle" font-size="11" font-weight="700" fill="${textColor}">${val}</text>
          <text x="${x + barWidth / 2}" y="${chartHeight - 5}" text-anchor="middle" font-size="11.5" font-weight="700" fill="${subColor}">${key}</text>
        </g>`;
    })
    .join("");

  container.innerHTML = `
    <svg width="100%" viewBox="0 0 ${width} ${chartHeight}" style="max-width:${width}px" aria-label="Grade Distribution">
      ${bars}
    </svg>
  `;
}

/* ---------- Admin Student Directory: Live Search, Filter, CRUD Modals ---------- */
function initStudentDirectory() {
  const filterForm = document.getElementById("studentFilterForm");
  const tableBody = document.getElementById("studentsTableBody");
  const resultCount = document.getElementById("studentResultCount");

  if (filterForm && tableBody) {
    let debounceTimer = null;

    const fetchFilteredStudents = async () => {
      const params = new URLSearchParams(new FormData(filterForm));
      const url = `/api/students?${params.toString()}`;
      try {
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();
        renderStudentsRows(data.students || [], tableBody, resultCount);
      } catch (err) {
        // Fallback silently if network interrupted
      }
    };

    const searchInput = filterForm.querySelector('input[name="q"]');
    if (searchInput) {
      searchInput.addEventListener("input", () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(fetchFilteredStudents, 220);
      });
    }

    filterForm.querySelectorAll("select").forEach((sel) => {
      sel.addEventListener("change", fetchFilteredStudents);
    });
  }

  // Delegate Edit / View / Delete button clicks
  document.addEventListener("click", async (e) => {
    const viewBtn = e.target.closest("[data-view-student]");
    if (viewBtn) {
      const sid = viewBtn.dataset.viewStudent;
      await openViewStudentModal(sid);
    }

    const editBtn = e.target.closest("[data-edit-student]");
    if (editBtn) {
      const sid = editBtn.dataset.editStudent;
      await openEditStudentModal(sid);
    }

    const delStudentBtn = e.target.closest("[data-delete-student]");
    if (delStudentBtn) {
      const sid = delStudentBtn.dataset.deleteStudent;
      const name = delStudentBtn.dataset.studentName || "this student";
      const form = document.getElementById("deleteConfirmForm");
      const msg = document.getElementById("deleteConfirmMessage");
      if (form && msg) {
        form.action = `/admin/students/${sid}/delete`;
        msg.textContent = `Are you sure you want to delete ${name}? All associated enrollments, attendance logs, and marks will be permanently removed.`;
        openModal("deleteConfirmModal");
      }
    }

    const editCourseBtn = e.target.closest("[data-edit-course]");
    if (editCourseBtn) {
      openEditCourseModal(editCourseBtn.dataset);
    }

    const enrollCourseBtn = e.target.closest("[data-enroll-course]");
    if (enrollCourseBtn) {
      await openCourseEnrollmentModal(enrollCourseBtn.dataset.enrollCourse);
    }

    const delCourseBtn = e.target.closest("[data-delete-course]");
    if (delCourseBtn) {
      const cid = delCourseBtn.dataset.deleteCourse;
      const cname = delCourseBtn.dataset.courseName || "this course";
      const form = document.getElementById("deleteConfirmForm");
      const msg = document.getElementById("deleteConfirmMessage");
      if (form && msg) {
        form.action = `/admin/courses/${cid}/delete`;
        msg.textContent = `Are you sure you want to delete course ${cname}? All enrollments, attendance, and marks for this course will also be deleted.`;
        openModal("deleteConfirmModal");
      }
    }
  });
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function statusBadgeClass(status) {
  if (status === "Active") return "badge-success";
  if (status === "Graduated") return "badge-info";
  return "badge-neutral";
}

function renderStudentsRows(students, tbody, countEl) {
  if (countEl) {
    countEl.textContent = `${students.length} student${students.length === 1 ? "" : "s"}`;
  }

  if (!students.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7">
          <div class="empty-state">
            <h4>No matching students found</h4>
            <p>Try adjusting your search keywords or filter criteria.</p>
          </div>
        </td>
      </tr>`;
    return;
  }

  tbody.innerHTML = students
    .map((s) => {
      const initials = (s.full_name || "ST")
        .split(" ")
        .map((p) => p[0])
        .slice(0, 2)
        .join("")
        .toUpperCase();
      const chips = (s.courses || [])
        .map((c) => `<span class="course-chip">${escapeHtml(c.code)}</span>`)
        .join("");
      const attColor =
        s.attendance_pct >= 75
          ? "success"
          : s.attendance_pct >= 60
          ? "warning"
          : "danger";

      return `
        <tr>
          <td>
            <div class="user-cell">
              <div class="avatar-circle sm">${escapeHtml(initials)}</div>
              <div>
                <div class="user-cell-name">${escapeHtml(s.full_name)}</div>
                <div class="user-cell-sub">${escapeHtml(s.roll_number)} &middot; ${escapeHtml(s.email)}</div>
              </div>
            </div>
          </td>
          <td>
            <div><strong>${escapeHtml(s.department)}</strong></div>
            <div class="user-cell-sub">Semester ${escapeHtml(s.semester)}</div>
          </td>
          <td>
            <div class="course-chips">${chips || '<span class="user-cell-sub">None</span>'}</div>
          </td>
          <td>
            <div style="min-width:100px">
              <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
                <span>${s.attendance_pct}%</span>
                <span class="user-cell-sub">${s.attendance_total} cls</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill ${attColor}" style="width:${s.attendance_pct}%"></div>
              </div>
            </div>
          </td>
          <td>
            <strong>${s.avg_marks}%</strong>
            <div class="user-cell-sub">GPA ${s.avg_gpa}</div>
          </td>
          <td><span class="badge ${statusBadgeClass(s.status)}">${escapeHtml(s.status)}</span></td>
          <td>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" class="btn btn-secondary btn-xs" data-view-student="${s.id}">View</button>
              <button type="button" class="btn btn-secondary btn-xs" data-edit-student="${s.id}">Edit</button>
              <button type="button" class="btn btn-outline-danger btn-xs"
                data-delete-student="${s.id}"
                data-student-name="${escapeHtml(s.full_name)}">Delete</button>
            </div>
          </td>
        </tr>`;
    })
    .join("");
}

async function openViewStudentModal(studentId) {
  const body = document.getElementById("viewStudentBody");
  if (!body) return;
  body.innerHTML = `<p style="color:var(--text-muted)">Loading student profile...</p>`;
  openModal("viewStudentModal");

  try {
    const res = await fetch(`/api/students/${studentId}`);
    if (!res.ok) throw new Error("Failed");
    const data = await res.json();
    const s = data.student;
    const m = data.metrics;
    const initials = (s.full_name || "ST")
      .split(" ")
      .map((p) => p[0])
      .slice(0, 2)
      .join("")
      .toUpperCase();

    const marksRows = data.marks.length
      ? data.marks
          .map(
            (mk) => `
          <tr>
            <td><strong>${escapeHtml(mk.course_code)}</strong> - ${escapeHtml(mk.course_name)}</td>
            <td>${escapeHtml(mk.exam_type)}</td>
            <td>${mk.score} / ${mk.max_score}</td>
            <td><strong>${mk.percentage}%</strong></td>
            <td><span class="badge ${mk.passed ? "badge-success" : "badge-danger"}">${escapeHtml(mk.letter)}</span></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="5" style="text-align:center;color:var(--text-muted)">No marks recorded yet.</td></tr>`;

    body.innerHTML = `
      <div style="display:flex;align-items:center;gap:16px;margin-bottom:20px;flex-wrap:wrap;">
        <div class="avatar-circle lg">${escapeHtml(initials)}</div>
        <div style="flex:1;min-width:200px;">
          <h3 style="margin:0 0 4px;">${escapeHtml(s.full_name)}</h3>
          <div style="color:var(--text-muted);font-size:13px;">
            ${escapeHtml(s.roll_number)} &bull; ${escapeHtml(s.department)} (Semester ${s.semester})
          </div>
          <div style="color:var(--text-muted);font-size:12.5px;margin-top:3px;">
            ${escapeHtml(s.email)} ${s.phone ? "&bull; " + escapeHtml(s.phone) : ""}
          </div>
        </div>
        <span class="badge ${statusBadgeClass(s.status)}">${escapeHtml(s.status)}</span>
      </div>

      <div class="kpi-grid" style="margin-bottom:18px;">
        <div class="kpi-card" style="padding:14px;">
          <div>
            <div class="kpi-label">Attendance</div>
            <div class="kpi-value" style="font-size:22px;">${m.attendance_pct}%</div>
          </div>
        </div>
        <div class="kpi-card" style="padding:14px;">
          <div>
            <div class="kpi-label">Average Marks</div>
            <div class="kpi-value" style="font-size:22px;">${m.avg_marks}%</div>
          </div>
        </div>
        <div class="kpi-card" style="padding:14px;">
          <div>
            <div class="kpi-label">GPA</div>
            <div class="kpi-value" style="font-size:22px;">${m.avg_gpa}</div>
          </div>
        </div>
        <div class="kpi-card" style="padding:14px;">
          <div>
            <div class="kpi-label">Enrolled Courses</div>
            <div class="kpi-value" style="font-size:22px;">${m.enrolled_count}</div>
          </div>
        </div>
      </div>

      <h4 style="margin:0 0 10px;">Academic Results</h4>
      <div class="table-responsive" style="border:1px solid var(--border-color);border-radius:8px;">
        <table class="table">
          <thead>
            <tr>
              <th>Course</th>
              <th>Exam</th>
              <th>Marks</th>
              <th>Percentage</th>
              <th>Grade</th>
            </tr>
          </thead>
          <tbody>${marksRows}</tbody>
        </table>
      </div>
    `;
  } catch (err) {
    body.innerHTML = `<p style="color:var(--danger)">Could not load student details.</p>`;
  }
}

async function openEditStudentModal(studentId) {
  const form = document.getElementById("editStudentForm");
  if (!form) return;

  try {
    const res = await fetch(`/api/students/${studentId}`);
    if (!res.ok) return;
    const data = await res.json();
    const s = data.student;
    const enrolledIds = new Set((data.courses || []).map((c) => c.id));

    form.action = `/admin/students/${studentId}/edit`;
    form.querySelector('[name="full_name"]').value = s.full_name || "";
    form.querySelector('[name="roll_number"]').value = s.roll_number || "";
    form.querySelector('[name="email"]').value = s.email || "";
    form.querySelector('[name="phone"]').value = s.phone || "";
    form.querySelector('[name="department"]').value = s.department || "Computer Science";
    form.querySelector('[name="semester"]').value = s.semester || 1;
    form.querySelector('[name="gender"]').value = s.gender || "Prefer not to say";
    form.querySelector('[name="date_of_birth"]').value = s.date_of_birth || "";
    form.querySelector('[name="address"]').value = s.address || "";
    form.querySelector('[name="status"]').value = s.status || "Active";
    form.querySelector('[name="password"]').value = "";

    form.querySelectorAll('input[name="course_ids"]').forEach((cb) => {
      cb.checked = enrolledIds.has(parseInt(cb.value, 10));
    });

    openModal("editStudentModal");
  } catch (err) {
    // ignore
  }
}

/* ---------- Course Modals ---------- */
function openEditCourseModal(dataset) {
  const form = document.getElementById("editCourseForm");
  if (!form) return;
  form.action = `/admin/courses/${dataset.editCourse}/edit`;
  form.querySelector('[name="code"]').value = dataset.code || "";
  form.querySelector('[name="name"]').value = dataset.name || "";
  form.querySelector('[name="department"]').value = dataset.department || "Computer Science";
  form.querySelector('[name="credits"]').value = dataset.credits || 3;
  form.querySelector('[name="semester"]').value = dataset.semester || 1;
  form.querySelector('[name="instructor"]').value = dataset.instructor || "";
  form.querySelector('[name="description"]').value = dataset.description || "";
  openModal("editCourseModal");
}

async function openCourseEnrollmentModal(courseId) {
  const form = document.getElementById("courseEnrollmentForm");
  const title = document.getElementById("enrollModalTitle");
  if (!form) return;

  try {
    const res = await fetch(`/admin/courses/${courseId}/enrollments`);
    if (!res.ok) return;
    const data = await res.json();
    const enrolled = new Set(data.enrolled_student_ids || []);

    form.action = `/admin/courses/${courseId}/enrollments`;
    if (title) {
      title.textContent = `Manage Enrollments: ${data.course.code} - ${data.course.name}`;
    }

    form.querySelectorAll('input[name="student_ids"]').forEach((cb) => {
      cb.checked = enrolled.has(parseInt(cb.value, 10));
    });
    openModal("courseEnrollmentModal");
  } catch (err) {
    // ignore
  }
}

/* ---------- Attendance Controls ---------- */
function initAttendanceControls() {
  const markAllPresent = document.getElementById("markAllPresentBtn");
  const markAllAbsent = document.getElementById("markAllAbsentBtn");

  if (markAllPresent) {
    markAllPresent.addEventListener("click", () => {
      document
        .querySelectorAll('.att-toggle-group input[value="Present"]')
        .forEach((r) => (r.checked = true));
      updateAttendanceSummaryCounters();
    });
  }

  if (markAllAbsent) {
    markAllAbsent.addEventListener("click", () => {
      document
        .querySelectorAll('.att-toggle-group input[value="Absent"]')
        .forEach((r) => (r.checked = true));
      updateAttendanceSummaryCounters();
    });
  }

  document.querySelectorAll(".att-toggle-group input").forEach((r) => {
    r.addEventListener("change", updateAttendanceSummaryCounters);
  });

  updateAttendanceSummaryCounters();
}

function updateAttendanceSummaryCounters() {
  const pEl = document.getElementById("countPresent");
  const lEl = document.getElementById("countLate");
  const aEl = document.getElementById("countAbsent");
  if (!pEl || !lEl || !aEl) return;

  const p = document.querySelectorAll('.att-toggle-group input[value="Present"]:checked').length;
  const l = document.querySelectorAll('.att-toggle-group input[value="Late"]:checked').length;
  const a = document.querySelectorAll('.att-toggle-group input[value="Absent"]:checked').length;
  pEl.textContent = p;
  lEl.textContent = l;
  aEl.textContent = a;
}

/* ---------- Marks & Results Controls ---------- */
function initMarksControls() {
  document.addEventListener("click", (e) => {
    const editMarkBtn = e.target.closest("[data-edit-mark]");
    if (editMarkBtn) {
      const form = document.getElementById("markModalForm");
      const title = document.getElementById("markModalTitle");
      if (!form) return;

      const d = editMarkBtn.dataset;
      if (title) title.textContent = "Edit Student Marks";
      form.querySelector('[name="mark_id"]').value = d.editMark;
      form.querySelector('[name="student_id"]').value = d.studentId;
      form.querySelector('[name="course_id"]').value = d.courseId;
      form.querySelector('[name="exam_type"]').value = d.examType;
      form.querySelector('[name="score"]').value = d.score;
      form.querySelector('[name="max_score"]').value = d.maxScore;
      form.querySelector('[name="remarks"]').value = d.remarks || "";
      openModal("markModal");
    }

    const addMarkBtn = e.target.closest("[data-add-mark]");
    if (addMarkBtn) {
      const form = document.getElementById("markModalForm");
      const title = document.getElementById("markModalTitle");
      if (!form) return;
      if (title) title.textContent = "Record Student Marks";
      form.reset();
      form.querySelector('[name="mark_id"]').value = "0";
      form.querySelector('[name="max_score"]').value = "100";
      openModal("markModal");
    }

    const delMarkBtn = e.target.closest("[data-delete-mark]");
    if (delMarkBtn) {
      const mid = delMarkBtn.dataset.deleteMark;
      const form = document.getElementById("deleteConfirmForm");
      const msg = document.getElementById("deleteConfirmMessage");
      if (form && msg) {
        form.action = `/admin/marks/${mid}/delete`;
        msg.textContent = "Are you sure you want to delete this marks record?";
        openModal("deleteConfirmModal");
      }
    }
  });
}
