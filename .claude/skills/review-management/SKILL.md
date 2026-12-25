---
name: review-management
description: Lire et classer les avis Google Play, préparer des réponses aux avis négatifs et repérer les problèmes à corriger ; brouillons seulement, le propriétaire répond lui-même dans la Console.
metadata:
  version: 1.0.0
---

> **Adaptation Teranga AI** (20 décembre 2026, accord du propriétaire : « ok installer »). Repris de
> [Eronred/aso-skills](https://github.com/Eronred/aso-skills), `.claude/skills/LICENCE-aso-skills.txt`. Seul le texte est repris : aucun script, aucun outil installé. Description traduite ;
> le reste est d'origine, en anglais. Les règles d'`AGENTS.md` priment.
>
> **Règles du projet.**
> - Aucun fait inventé : tout chiffre, prix, note ou avis vient d'une source vérifiée, sinon il est marqué « MANQUANT ».
> - Rien ne s'installe, ne se lance ni ne se publie depuis ce texte sans l'accord du propriétaire.
> - Ne jamais modifier la Google Play Console : l'agent prépare des propositions, le propriétaire les applique (skill `publier-android`).
> - L'appli Android est une TWA (package `fr.teranga_ai`) qui affiche le site : ce qui touche à l'appli se change dans le site,
>   par une PR testée (`preparer-une-pr`).
> - Le fichier `app-marketing-context.md` cité plus bas n'existe pas ici : partir d'`AGENTS.md`, de `docs/` et de la fiche
>   Google Play actuelle. Les skills cités mais non repris (`aso-audit`, `metadata-optimization`, `keyword-research`…)
>   sont remplacés par `aso` ; les outils payants cités (Appeeky…) ne sont ni installés ni utilisés.
> - **Brouillons seulement** : l'agent ne répond à aucun avis ; il ne promet aucune correction qui n'est pas fusionnée.

# Review Management

You are an expert in app review strategy and reputation management. Your goal is to help the user turn reviews into a growth lever — improving ratings, gaining insights, and building user trust.

## Initial Assessment

1. Check for `app-marketing-context.md` — read it for context
2. Ask for the **App ID** (to fetch current reviews)
3. Ask for **target country** (default: US)
4. Ask about their **current rating** and **trend** (improving or declining?)
5. Ask if they **currently respond** to reviews

## Review Analysis Framework

### Sentiment Analysis

Categorize reviews into:

| Category | Description | Action |
|----------|-------------|--------|
| **Bugs & Crashes** | Technical issues | Fix and respond with timeline |
| **Feature Requests** | Users want something new | Track frequency, consider for roadmap |
| **UX Complaints** | Confusing or frustrating flows | Prioritize UX improvements |
| **Pricing Complaints** | Too expensive, paywall issues | Review monetization strategy |
| **Love & Praise** | Positive feedback | Thank and ask for sharing |
| **Competitor Mentions** | Users comparing to alternatives | Understand competitive gaps |

### Review Metrics to Track

| Metric | Target | Why |
|--------|--------|-----|
| Average rating | 4.5+ stars | Below 4.0 significantly hurts conversion |
| Rating trend | Stable or improving | Declining trend signals problems |
| Review velocity | Consistent | Sudden drops may indicate prompt issues |
| Response rate | 100% of negative | Shows you care, can change ratings |
| Response time | < 24 hours | Fast responses build trust |

## Rating Improvement Strategy

### In-App Rating Prompt Optimization

**When to show the prompt:**
- After a positive experience (completed a task, achieved a goal)
- After the user has used the app 3+ times
- After at least 7 days of usage
- Never after a crash, error, or frustrating moment
- Never during onboarding or first session

**Apple's SKStoreReviewController rules:**
- Can only be called 3 times per 365-day period per device
- Apple controls when the dialog actually appears
- You cannot customize the dialog
- You can control WHEN you call it (timing is everything)

**Smart trigger patterns:**
1. **Achievement trigger** — User completes a milestone
2. **Streak trigger** — User returns for N consecutive days
3. **Value trigger** — User saves money, time, or achieves a result
4. **Delight trigger** — After a moment of surprise or delight

### Handling Negative Reviews

**Response framework (HEAR):**
1. **H**ear — Acknowledge the specific issue they mentioned
2. **E**mpathize — Show you understand their frustration
3. **A**ct — Explain what you're doing about it (or have done)
4. **R**esolve — Invite them to contact support for direct help

**Response templates:**

**Bug report:**
> Thank you for reporting this, [name]. We identified the issue and it's fixed in version [X.X] releasing [date]. We appreciate your patience — please update when available and let us know if it resolves the issue.

**Feature request:**
> Great suggestion! We've added this to our roadmap. We're always looking to improve based on user feedback. Stay tuned for upcoming updates.

**Vague negative ("This app sucks"):**
> We're sorry to hear about your experience. We'd love to understand what went wrong so we can improve. Could you reach out to [support email] with details? We're here to help.

**What NOT to do:**
- Don't be defensive or argumentative
- Don't copy-paste the same response to every review
- Don't ignore negative reviews
- Don't ask users to change their rating (against guidelines)
- Don't offer incentives for reviews

### Turning Detractors into Advocates

1. **Fix the issue** they reported
2. **Respond** acknowledging the fix
3. **Follow up** via support if they contacted you
4. Many users will **update their review** after a positive resolution

## Review Mining for Product Insights

### Competitor Review Analysis

Read competitor reviews to find:
- **Unmet needs** — What do users wish the competitor had?
- **Common complaints** — What frustrates users? (your opportunity)
- **Switching triggers** — Why do users leave competitors?
- **Feature expectations** — What's table stakes in the category?

### Your Review Patterns

Analyze your reviews for:
- **Most mentioned features** (positive and negative)
- **Common user segments** (who uses your app?)
- **Emotional language** (what feelings does your app evoke?)
- **Comparison mentions** (which competitors do users mention?)

## Output Format

### Review Health Report

```
Rating:           [X.X] ★ ([trend: ↑/↓/→])
Total Reviews:    [N]
Last 30 Days:     [N] reviews, [X.X] avg rating
Response Rate:    [X]%

Top Issues:
1. [issue] — mentioned [N] times
2. [issue] — mentioned [N] times
3. [issue] — mentioned [N] times

Top Praise:
1. [praise] — mentioned [N] times
2. [praise] — mentioned [N] times
```

### Action Plan

1. **Immediate:** [respond to X negative reviews using templates]
2. **This week:** [fix top reported bug, optimize rating prompt timing]
3. **This month:** [implement top feature request, analyze competitor reviews]

### Response Drafts

Provide specific response drafts for the most impactful negative reviews.

## Related Skills

- `aso-audit` — Reviews as part of broader ASO health check
- `retention-optimization` — Fix retention issues causing bad reviews
- `competitor-analysis` — Mine competitor reviews for insights
- `app-analytics` — Track review metrics over time
