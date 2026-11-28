"use strict";

const recurrenceSelect = document.querySelector("#id_recurrence_type");
const weeklyDays = document.querySelector("[data-weekly-days]");
const reminderForm = document.querySelector(".reminder-form");
const dateField = document.querySelector("#id_date");
const timeField = document.querySelector("#id_time");
const scheduleError = document.querySelector("[data-schedule-error]");

function updateWeeklyDaysVisibility() {
  if (!recurrenceSelect || !weeklyDays) return;
  const isWeekly = recurrenceSelect.value === "weekly";
  weeklyDays.hidden = !isWeekly;
  weeklyDays.setAttribute("aria-hidden", String(!isWeekly));
}

recurrenceSelect?.addEventListener("change", updateWeeklyDaysVisibility);
recurrenceSelect?.addEventListener("change", updateTimeMinimum);
updateWeeklyDaysVisibility();

function updateTimeMinimum() {
  if (!dateField || !timeField || !reminderForm) return;
  const nowDate = reminderForm.dataset.nowDate;
  const originalDate = reminderForm.dataset.originalDate;
  const originalTime = reminderForm.dataset.originalTime;

  if (dateField.value === nowDate) {
    if (recurrenceSelect?.value !== "once") {
      timeField.removeAttribute("min");
      return;
    }
    timeField.min = originalDate === nowDate && originalTime
      ? (originalTime < reminderForm.dataset.nowTime ? originalTime : reminderForm.dataset.nowTime)
      : reminderForm.dataset.nowTime;
  } else {
    timeField.removeAttribute("min");
  }
}

function isUnchangedSchedule() {
  return dateField.value === reminderForm.dataset.originalDate
    && timeField.value === reminderForm.dataset.originalTime;
}

function validateSchedule(event) {
  if (!dateField || !timeField || !reminderForm) return;
  const nowDate = reminderForm.dataset.nowDate;
  const isPastDate = dateField.value < nowDate;
  const isPastOneTime = recurrenceSelect?.value === "once"
    && dateField.value === nowDate
    && timeField.value <= reminderForm.dataset.nowTime;

  if ((isPastDate || isPastOneTime) && !isUnchangedSchedule()) {
    event.preventDefault();
    scheduleError.hidden = false;
    dateField.setCustomValidity(scheduleError.textContent.trim());
    timeField.setCustomValidity(scheduleError.textContent.trim());
    dateField.reportValidity();
    return;
  }

  scheduleError.hidden = true;
  dateField.setCustomValidity("");
  timeField.setCustomValidity("");
}

dateField?.addEventListener("change", () => {
  dateField.setCustomValidity("");
  timeField.setCustomValidity("");
  scheduleError.hidden = true;
  updateTimeMinimum();
});
timeField?.addEventListener("change", () => {
  dateField.setCustomValidity("");
  timeField.setCustomValidity("");
  scheduleError.hidden = true;
});
reminderForm?.addEventListener("submit", validateSchedule);
updateTimeMinimum();

document.querySelectorAll("[data-counter]").forEach((field) => {
  const counter = document.querySelector(`[data-counter-output="${field.dataset.counter}"]`);
  if (!counter) return;
  const updateCount = () => {
    counter.textContent = String(field.value.length);
  };
  field.addEventListener("input", updateCount);
  updateCount();
});
