"use strict";

document.addEventListener("DOMContentLoaded", () => {
  // 1. Delete confirmation modal population (safe textContent, never innerHTML)
  const deleteModal = document.getElementById("deleteStudentModal");
  if (deleteModal) {
    deleteModal.addEventListener("show.bs.modal", (event) => {
      const trigger = event.relatedTarget;
      if (!trigger) return;

      const deleteUrl = trigger.getAttribute("data-delete-url") || "#";
      const studentName = trigger.getAttribute("data-student-name") || "this student";
      const studentMeta = trigger.getAttribute("data-student-meta") || "";

      const form = document.getElementById("deleteStudentForm");
      const nameEl = document.getElementById("deleteStudentName");
      const metaEl = document.getElementById("deleteStudentMeta");

      if (form) form.setAttribute("action", deleteUrl);
      if (nameEl) nameEl.textContent = studentName;
      if (metaEl) metaEl.textContent = studentMeta;
    });
  }

  // 2. Auto-dismiss success flash messages after 5 seconds
  document.querySelectorAll('.alert[data-auto-dismiss="true"]').forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const instance = window.bootstrap.Alert.getOrCreateInstance(alertEl);
        instance.close();
      }
    }, 5000);
  });

  // 3. Smart course suggestions based on selected department
  const deptInput = document.getElementById("department");
  const courseList = document.getElementById("course-options");
  const courseMapEl = document.getElementById("courses-by-dept-data");

  if (deptInput && courseList && courseMapEl) {
    let coursesByDept = {};
    try {
      coursesByDept = JSON.parse(courseMapEl.textContent || "{}");
    } catch {
      coursesByDept = {};
    }

    const allCourses = [...new Set(Object.values(coursesByDept).flat())].sort();

    const refreshCourseSuggestions = () => {
      const selectedDept = deptInput.value.trim();
      const options = coursesByDept[selectedDept] || allCourses;
      courseList.replaceChildren();
      options.forEach((courseName) => {
        const opt = document.createElement("option");
        opt.value = courseName;
        courseList.appendChild(opt);
      });
    };

    deptInput.addEventListener("change", refreshCourseSuggestions);
    deptInput.addEventListener("input", () => {
      if (Object.prototype.hasOwnProperty.call(coursesByDept, deptInput.value.trim())) {
        refreshCourseSuggestions();
      }
    });
  }

  // 4. Student form ARIA sync + submit focus routing + double-submit guard
  const studentForm = document.querySelector(".student-form");
  if (studentForm) {
    const flagged = new WeakSet();

    const linkError = (el, showError) => {
      const errorId = el.dataset.error;
      if (!errorId) return;
      const ids = (el.getAttribute("aria-describedby") || "")
        .split(/\s+/)
        .filter((id) => id && id !== errorId);
      if (showError) ids.push(errorId);
      if (ids.length) el.setAttribute("aria-describedby", ids.join(" "));
      else el.removeAttribute("aria-describedby");
    };

    const syncAria = (el) => {
      if (!el.matches?.("input, select, textarea")) return;
      const isServerInvalid = el.classList.contains("is-invalid");
      let isUserInvalid = false;
      try {
        isUserInvalid = el.matches(":user-invalid");
      } catch {
        isUserInvalid = false;
      }

      if (isServerInvalid || isUserInvalid) {
        el.setAttribute("aria-invalid", "true");
        linkError(el, true);
        flagged.add(el);
      } else if (flagged.has(el) || el.getAttribute("aria-invalid") !== "true") {
        el.setAttribute("aria-invalid", "false");
        linkError(el, false);
        flagged.delete(el);
      }
    };

    // Clear server-side invalid class as soon as the user edits that field
    studentForm.addEventListener("input", (event) => {
      const target = event.target;
      if (target.classList?.contains("is-invalid")) {
        target.classList.remove("is-invalid");
      }
      syncAria(target);
    });

    studentForm.addEventListener("blur", (event) => syncAria(event.target), true);
    studentForm.addEventListener("change", (event) => {
      const target = event.target;
      if (target.classList?.contains("is-invalid")) {
        target.classList.remove("is-invalid");
      }
      syncAria(target);
    }, true);

    studentForm.addEventListener("submit", (event) => {
      if (!studentForm.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();

        studentForm.querySelectorAll("input, select, textarea").forEach((el) => {
          if (!el.validity.valid) {
            el.classList.add("is-invalid");
            el.setAttribute("aria-invalid", "true");
            linkError(el, true);
          }
        });

        const firstInvalid = studentForm.querySelector(":invalid");
        if (firstInvalid) firstInvalid.focus();
        return;
      }

      // Guard against accidental double submissions
      const submitBtn = studentForm.querySelector('button[type="submit"]');
      if (submitBtn) {
        submitBtn.disabled = true;
      }
    });

    // Focus first server-side error field on reload
    const firstServerError = studentForm.querySelector(".is-invalid");
    if (firstServerError) {
      firstServerError.focus();
    }
  }
});
