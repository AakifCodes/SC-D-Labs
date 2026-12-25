# CSE-301 — Lab 10: Student Portal System (eDU SMARTZ)

**Course:** CSE-301 Software Construction and Development (UIT University)  
**Student:** Muhammad Akif Alvi (`24SP-028-SE`)  
**Date:** 19 Oct 2026

This repository documents **Lab 10**, a full-featured **Student Portal System (`eDU SMARTZ`)** designed with **Role-Based Access Control (RBAC)** supporting both **Student** and **Admin** roles.

## 🔐 Authentication & Access
* Login portal with institutional email/roll number and password.
* Instant 1-click role switching between **Student** and **Portal Admin**.

## 🎓 Student Portal Features
* **Dashboard:** Overview of current dues/balance, cumulative GPA, registered courses, average attendance, degree completion progress, financial ledger summary, academic todo list, and recent activity.
* **Courses:** Enrolled courses catalog with credit hours, faculty instructors, room allocations, and class timings.
* **Exams & Results:**
  * Assessment results matrix (marks, grades, status).
  * Exam seating plan & hall allotments.
  * Online examination portal.
  * Student unofficial transcript & print admit card.
* **Fees & Finance:** Student general ledger report and advance fee receipts history.
* **General:** Weekly class timetable, todo list & task tracker, attendance registry, new communication, academic curriculum road map, student workflow applications, change password, and PLO attainment.
* **Registration:** Online semester course registration with credit-hour validation.

## 🛠️ Administrator Portal Features
* **Dashboard Overview:** Summary of total students, active courses, security mode (`ADMIN / STUDENT`), API health (`FastAPI | MongoDB Engine`), and portal broadcasts.
* **Students Management:** Registered students directory with add/delete controls.
* **Course Offerings Management:** Manage university course catalog, credits, rooms, and schedules.
* **Attendance Registry Management:** Record, update, and audit student attendance.
* **Results & Grading Management:** Publish midterm, quiz, and sessional scores.
* **Assignments & Submissions Review:** Create assignments and evaluate student submissions.
* **Circulars & Announcements:** Broadcast university notifications, memos, and exam schedules.

## 🧱 Tech Stack (Shown in System)
* **Backend:** FastAPI
* **Database:** MongoDB Engine
* **Architecture:** RBAC (`ADMIN` & `STUDENT`)