---
name: ptrm-assets
description: Where and how to use the PTRM-MIS logo, illustrations and icons in the Django + Tailwind templates. Use whenever adding or editing a template that needs a logo, hero image, icon, empty state or error image.
---

# PTRM-MIS Assets Skill

All assets are **SVG** (sharp on any screen, tiny file size, no extra tools). They use only the 3 brand colors: Blue `#0056B9`, Green `#198754`, Red `#C62828`.

## 1. Setup (2 minutes)

Copy `static/img/` into your project root, then in `settings.py`:

```python
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
```

Every template that uses images starts with `{% load static %}`.

## 2. Where Each Asset Goes

| File | Use it in | Template | Tailwind size |
|---|---|---|---|
| `logo.svg` | Navbar (white background) | `base.html` | `h-10 w-auto` |
| `logo-white.svg` | Footer or any blue background | `base.html` | `h-9 w-auto` |
| `logo-icon.svg` | Browser tab icon (favicon) and mobile navbar | `base.html` `<head>` | `h-9 w-9` |
| `hero.svg` | Home page, right side of hero section | `home.html` | `w-full max-w-lg` |
| `icon-daily-log.svg` | Home page feature card 1: Daily Recovery Logs | `home.html` | `h-14 w-14` |
| `icon-alert.svg` | Home page feature card 2: Real-Time Clinical Alerts | `home.html` | `h-14 w-14` |
| `icon-analytics.svg` | Home page feature card 3: Dual-Axis Analytics | `home.html` | `h-14 w-14` |
| `login-side.svg` | Left panel of login page (hide on phones) | `login.html` | `hidden md:block h-full w-full object-cover` |
| `empty-state.svg` | Any list with no data (no patients, no logs, no alerts) | `patient_list.html`, `portal.html`, `dashboard.html` | `mx-auto w-48` |
| `error-403.svg` | Access denied page | `errors/403.html` | `mx-auto w-56` |

## 3. Copy-Paste Snippets

**Favicon and logo (`base.html`)**

```html
{% load static %}
<link rel="icon" type="image/svg+xml" href="{% static 'img/logo-icon.svg' %}">

<a href="/" class="flex items-center">
  <img src="{% static 'img/logo.svg' %}" alt="PTRM-MIS Kabeza Health Center" class="h-10 w-auto hidden sm:block">
  <img src="{% static 'img/logo-icon.svg' %}" alt="PTRM-MIS" class="h-9 w-9 sm:hidden">
</a>
```

**Hero (`home.html`)**

```html
<section class="grid md:grid-cols-2 gap-8 items-center py-12">
  <div>
    <h1 class="text-4xl font-extrabold text-primary">Continuous Post-Discharge Care</h1>
    <p class="mt-4 text-slate-700">Track recovery at home. Catch problems early.</p>
    <a href="{% url 'login' %}" class="inline-block mt-6 bg-primary text-white rounded-lg px-5 py-3">Get Started / Sign In</a>
  </div>
  <img src="{% static 'img/hero.svg' %}" alt="Dashboard and phone showing patient recovery tracking" class="w-full max-w-lg mx-auto">
</section>
```

**Feature cards (`home.html`)**

```html
<div class="bg-white rounded-xl border border-slate-200 p-6">
  <img src="{% static 'img/icon-alert.svg' %}" alt="" class="h-14 w-14">
  <h3 class="mt-4 font-semibold text-slate-700">Real-Time Clinical Alerts</h3>
  <p class="text-sm text-slate-500">Get notified when pain or mobility values become dangerous.</p>
</div>
```

**Login split layout (`login.html`)**

```html
<div class="min-h-screen grid md:grid-cols-2">
  <img src="{% static 'img/login-side.svg' %}" alt="" class="hidden md:block h-full w-full object-cover">
  <div class="flex items-center justify-center p-8"> <!-- login form here --> </div>
</div>
```

**Reusable empty state (`templates/partials/empty.html`)**

```html
{% load static %}
<div class="text-center py-12">
  <img src="{% static 'img/empty-state.svg' %}" alt="" class="mx-auto w-48">
  <p class="mt-4 font-semibold text-slate-700">{{ title|default:"Nothing here yet" }}</p>
  <p class="text-sm text-slate-500">{{ text|default:"Records will appear here once they are added." }}</p>
</div>
```

Use it with:
`{% include "partials/empty.html" with title="No alerts" text="All patients are recovering well." %}`

**403 page (`errors/403.html`)**

```html
<div class="text-center py-16">
  <img src="{% static 'img/error-403.svg' %}" alt="" class="mx-auto w-56">
  <h1 class="mt-6 text-2xl font-bold text-danger">Access Denied</h1>
  <p class="text-slate-600">Your role does not have permission to open this page.</p>
  <a href="/" class="inline-block mt-6 bg-primary text-white rounded-lg px-5 py-2">Back to my page</a>
</div>
```

## 4. Rules

1. **Decorative images get `alt=""`**. Meaningful images (logo, hero) get a short descriptive `alt`.
2. **Never stretch.** Set width or height only (`h-10 w-auto`), not both.
3. **Never recolor** the logo. Use `logo.svg` on white and `logo-white.svg` on blue.
4. **Red only means alert.** Use `icon-alert.svg` and `error-403.svg` only for real warnings or denied access.
5. **Don't add more images** than listed above. One hero, three icons, one empty state is enough for this project.
6. **Keep the logo clear space** equal to the height of the cross icon on every side.
7. Logo text uses system fonts. If you need the exact look in a printed report, open `logo.svg` in a browser and save as PDF.
