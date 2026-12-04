"use strict";

(() => {
  const data = JSON.parse(document.getElementById("cv-data").textContent);
  const roleControl = document.getElementById("role-select");
  const download = document.getElementById("pdf-download");
  const prefix = download.dataset.prefix;
  let activeRole;
  let activeLanguage;

  const escape = (value) => String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
  const bullets = (items) => `<ul>${items.map((item) => `<li>${escape(item)}</li>`).join("")}</ul>`;
  const section = (title, content, compact = false) =>
    `<section${compact ? ' class="compact-section"' : ""}><h2>${escape(title)}</h2>${content}</section>`;

  function render(role, language, updateUrl = true) {
    const copy = data.languages[language];
    const labels = copy.labels;
    const profile = copy.profiles[role];
    const person = data.person;
    activeRole = role;
    activeLanguage = language;

    const header = `<header class="resume-header"><h1>${escape(person.name)}</h1>
      <p class="target-title">${escape(profile.title)}</p>
      <p class="contact">${escape(person.location)}<br>
      <a href="mailto:${escape(person.email)}">${escape(person.email)}</a> | <a href="tel:${escape(person.phoneHref)}">${escape(person.phone)}</a><br>
      <a href="${escape(person.linkedin)}" target="_blank" rel="noopener noreferrer">${escape(person.linkedin.replace("https://www.", "").replace(/\/$/, ""))}</a></p></header>`;
    const skills = profile.skills.map((skill) => `<p class="skill"><strong>${escape(skill.label)}:</strong> ${escape(skill.text)}</p>`).join("");
    const job = `<h3>${escape(copy.jobTitle)}</h3><p class="job-line">Deloitte | 2022 - ${escape(labels.present)}</p>` +
      bullets(profile.experienceOrder.map((key) => copy.experience[key]));
    const projects = profile.projects.map((selection) => {
      const project = copy.projects[selection.id];
      const links = (project.links || []).map((link) => `<a href="${escape(link.url)}" target="_blank" rel="noopener noreferrer">${escape(link.label)}</a>`).join(" | ");
      return `<article class="project"><h3>${escape(project.title)}</h3><p class="stack">${escape(project.stack)}</p>` +
        (links ? `<p class="stack">${links}</p>` : "") + bullets(selection.bullets.map((key) => project.bullets[key])) + "</article>";
    }).join("");
    const education = [...copy.education].sort((a, b) => Number(b.year) - Number(a.year)).map((item) =>
      `<p class="education-item"><strong>${escape(item.title)}</strong><span>${escape(item.institution)} | ${escape(item.year)} | ${escape(labels.completed)}</span></p>`).join("");

    document.getElementById("cv").innerHTML = header +
      section(labels.summary, `<p>${escape(profile.summary)}</p>`) + section(labels.skills, skills) +
      section(labels.experience, job) + section(labels.projects, projects) + section(labels.education, education) +
      section(labels.certifications, `<p>${escape(copy.certifications)}</p>`, true) +
      section(labels.languages, `<p>${escape(copy.spokenLanguages)}</p>`, true) +
      section(labels.additional, `<p>${escape(copy.additional)}</p>`, true);

    document.documentElement.lang = language === "es" ? "es-AR" : "en";
    document.title = `${person.name} - ${profile.title}`;
    document.querySelector('meta[name="description"]').content = profile.summary;
    document.getElementById("role-label").textContent = labels.roleSelector;
    document.getElementById("language-label").textContent = labels.languageSelector;
    document.getElementById("skip-link").textContent = labels.skip;
    document.getElementById("page-footer").textContent = labels.footer;
    roleControl.innerHTML = data.roleOrder.map((key) => `<option value="${key}">${escape(copy.profiles[key].title)}</option>`).join("");
    roleControl.value = role;
    const filename = `Franco_Spadoni_${role.replaceAll("-", "_")}_${language.toUpperCase()}.pdf`;
    download.href = `${prefix}PDFs/${filename}`;
    download.download = filename;
    download.textContent = labels.download;
    download.title = labels.pdfNote;
    document.querySelectorAll(".language-button").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.language === language));
    });
    if (updateUrl) {
      const url = new URL(window.location.href);
      url.searchParams.set("role", role);
      url.searchParams.set("lang", language);
      // Some browsers restrict History and Storage on file:// previews.
      try { window.history.replaceState(null, "", url); } catch { /* Keep the CV usable. */ }
    }
    try { localStorage.setItem("cv-language", language); } catch { /* Storage is optional. */ }
  }

  function readLocation() {
    const params = new URLSearchParams(window.location.search);
    const requestedRole = params.get("role");
    const requestedLanguage = params.get("lang");
    let savedLanguage;
    try { savedLanguage = localStorage.getItem("cv-language"); } catch { /* Use the page language. */ }
    const isSpanishPath = /\/es(?:\/index\.html|\/)?$/.test(window.location.pathname);
    const fallbackLanguage = isSpanishPath || document.documentElement.lang.startsWith("es") ? "es" : "en";
    const language = Object.hasOwn(data.languages, requestedLanguage) ? requestedLanguage :
      (isSpanishPath ? "es" : (Object.hasOwn(data.languages, savedLanguage) ? savedLanguage : fallbackLanguage));
    const role = data.roleOrder.includes(requestedRole) ? requestedRole : data.defaultRole;
    render(role, language, false);
  }

  roleControl.addEventListener("change", () => render(roleControl.value, activeLanguage));
  document.querySelectorAll(".language-button").forEach((button) => {
    button.addEventListener("click", () => render(activeRole, button.dataset.language));
  });
  window.addEventListener("popstate", readLocation);
  readLocation();
})();
