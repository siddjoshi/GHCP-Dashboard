# Power BI Quick Reference - User Usage Dashboard

## 🚀 Quick Start (5 Minutes)

### 1. Import Data
```
Home → Get Data → Text/CSV → Select copilot-user-usage.csv → Load
```

### 2. Create Top 5 Essential Measures

```DAX
Total Users = COUNTROWS('copilot-user-usage')

Overall Acceptance Rate = 
DIVIDE(SUM([acceptances]), SUM([completions]), 0) * 100

Active Users = 
CALCULATE(COUNTROWS('copilot-user-usage'), [completions] > 0)

Avg Days Active = AVERAGE([days_active])

Total LOC Added = SUM([loc_added])
```

### 3. Create 3 Key Visuals

1. **Card**: `Overall Acceptance Rate` (format as %)
2. **Bar Chart**: Top 20 users by `acceptance_rate`
3. **Donut Chart**: Count of users by `top_feature`

---

## 📊 Dashboard At-A-Glance

### Page 1: Executive Summary
- **Purpose**: High-level overview for leadership
- **Key Metrics**: Total users, acceptance rate, LOC added
- **Visuals**: KPI cards, top users chart, activity distribution

### Page 2: User Adoption
- **Purpose**: Understand engagement patterns
- **Key Metrics**: Days active, adoption rate, activity levels
- **Visuals**: Scatter plot, histogram, user table

### Page 3: Productivity
- **Purpose**: Measure coding efficiency
- **Key Metrics**: LOC metrics, completion efficiency
- **Visuals**: Gauges, line charts, matrix

### Page 4: Technology Stack
- **Purpose**: Analyze tool and language usage
- **Key Metrics**: Language distribution, model adoption
- **Visuals**: Treemap, column charts, pie charts

### Page 5: Power Users
- **Purpose**: Identify and analyze top performers
- **Key Metrics**: Productivity score, engagement patterns
- **Visuals**: Top 50 table, scatter plot, funnel

---

## 🎯 Most Important Measures

### Core Metrics
| Measure | Formula | Purpose |
|---------|---------|---------|
| Total Users | `COUNTROWS()` | User count |
| Overall Acceptance Rate | `SUM(acceptances)/SUM(completions)*100` | Success metric |
| Avg Days Active | `AVERAGE([days_active])` | Engagement |
| Total Completions | `SUM([completions])` | Volume metric |
| Total LOC Added | `SUM([loc_added])` | Output metric |

### Calculated Columns
| Column | Formula | Use Case |
|--------|---------|----------|
| Activity Level | Segment by `days_active` | User categorization |
| Acceptance Category | Segment by `acceptance_rate` | Performance groups |
| Net LOC | `[loc_added] - [loc_deleted]` | True productivity |

---

## 🎨 Visual Quick Guide

### Best Visual Types by Data

| Data Type | Recommended Visual | Example |
|-----------|-------------------|---------|
| Single KPI | Card | Total Users: 540 |
| Top N List | Bar Chart | Top 20 users |
| Distribution | Histogram/Column | Acceptance rate bins |
| Proportions | Donut/Pie Chart | Feature breakdown |
| Comparison | Clustered Column | Languages vs features |
| Correlation | Scatter Plot | Days active vs rate |
| Hierarchy | Treemap | Language distribution |
| Detailed Data | Table/Matrix | User details |
| Progress | Gauge | Acceptance vs target |
| Flow | Funnel | Engagement stages |

---

## ⚡ Power Tips

### Top 10 Productivity Hacks

1. **Use Ctrl+C/V** in DAX editor to copy measures
2. **Format Painter** (Alt+H+F+P) for consistent styling
3. **Ctrl+Click** visuals to multi-select
4. **Bookmarks** for saving filter states
5. **Sync Slicers** across pages for consistency
6. **Custom Tooltips** for additional context
7. **Field Parameters** for dynamic measure selection
8. **Performance Analyzer** to identify slow visuals
9. **Selection Pane** to manage visual layers
10. **Format Painter** for consistent visual styling

### Keyboard Shortcuts
- `Ctrl + S` - Save
- `Ctrl + N` - New page
- `Alt + F1` - Insert visual
- `Ctrl + D` - Duplicate visual
- `Ctrl + G` - Group visuals
- `F5` - Start slideshow
- `Ctrl + /` - Show hidden visuals

---

## 🔍 Common Filters

### Pre-Built Filter Configurations

**High Performers**
```
acceptance_rate >= 25
AND days_active >= 10
```

**New Users**
```
days_active < 5
```

**Active but Low Acceptance**
```
days_active >= 10
AND acceptance_rate < 15
```

**Feature Champions**
```
top_feature = "Agent"
AND interactions > 100
```

---

## 📈 Benchmarks & Targets

### Suggested KPI Targets

| Metric | Target | Good | Excellent |
|--------|--------|------|-----------|
| Overall Acceptance Rate | 20% | 25% | 30%+ |
| Avg Days Active | 7 | 10 | 15+ |
| % Users w/ 3+ Days | 60% | 75% | 90%+ |
| Adoption Rate | 70% | 85% | 95%+ |
| Avg Completions/User | 200 | 500 | 1000+ |

### Industry Benchmarks
- **Code Completion Acceptance**: 18-27%
- **Daily Active Users**: 40-60% of licensed users
- **LOC Added per User**: 100-500 per week

---

## 🎨 Color Palette

### GitHub Theme
```
Primary:   #0969DA (Blue)
Success:   #1F883D (Green)
Warning:   #BF8700 (Orange)
Danger:    #CF222E (Red)
Neutral:   #656D76 (Gray)
Background: #F6F8FA (Light)
```

### Conditional Formatting Rules

**Acceptance Rate**
- 🟢 Green: ≥25%
- 🟡 Yellow: 15-25%
- 🔴 Red: <15%

**Days Active**
- 🟢 Green: ≥15
- 🟡 Yellow: 7-14
- 🔴 Red: <7

---

## ⚠️ Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| Blanks in data | Use `IF(ISBLANK(), "Unknown", value)` |
| Slow performance | Reduce visuals per page (max 10-12) |
| Wrong totals | Check if using SUM vs CALCULATE |
| Cross-filter not working | Check Edit Interactions |
| Slicer not filtering | Verify relationships/fields |

---

## 📱 Mobile Layout Tips

1. Create phone layout: View → Mobile Layout
2. Prioritize top 3-5 visuals
3. Use card visuals for KPIs
4. Stack vertically
5. Test on actual device

---

## 🔗 Quick Links

- **Full Guide**: [POWERBI_USER_USAGE_DASHBOARD.md](POWERBI_USER_USAGE_DASHBOARD.md)
- **Transform Guide**: [USER_USAGE_TRANSFORM.md](USER_USAGE_TRANSFORM.md)
- **DAX Reference**: [DAX_MEASURES_COMPREHENSIVE.md](DAX_MEASURES_COMPREHENSIVE.md)
- **Power BI Docs**: https://docs.microsoft.com/power-bi/

---

## 📋 Pre-Flight Checklist

Before publishing your dashboard:

- [ ] All measures calculated correctly
- [ ] Conditional formatting applied
- [ ] Cross-filtering configured
- [ ] Slicers synced across pages
- [ ] Alt text added to visuals
- [ ] Report tested with filters
- [ ] Performance acceptable (<5s load)
- [ ] Color blind friendly
- [ ] Mobile layout created
- [ ] Q&A enabled

---

## 🎓 Learning Path

### Beginner (Week 1)
1. Import data and create basic visuals
2. Build 5 essential measures
3. Create Executive Summary page

### Intermediate (Week 2)
4. Add calculated columns
5. Configure slicers and filters
6. Build User Adoption page

### Advanced (Week 3)
7. Create drill-through pages
8. Add custom tooltips
9. Build all 5 pages

### Expert (Week 4)
10. Optimize performance
11. Publish to service
12. Set up scheduled refresh

---

**Pro Tip**: Start simple! Build one page at a time, test thoroughly, then move to the next. Your first dashboard doesn't need to be perfect—iterate based on user feedback.

---

**Quick Reference Version**: 1.0  
**Last Updated**: December 16, 2025
