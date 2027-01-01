# BloatOff Design System

Direction: Precision & Density (developer utility, data-heavy table)
Foundation: Cool slate, borders-only depth (no shadows)
Sources: ui-ux-pro-max design system (dark slate + green accent), Anthropic frontend-design (distinctive subject-grounded choices), interface-design (tokens + memory)

## Tokens

### Spacing (base 4)
Scale: 4, 8, 12, 16, 24, 32
Page margins: 24–32 · Card padding: 16 · Section gaps: 12–16

### Colors (AMOLED black palette — no blue, no green hacker theme)
- background:  #000000 (true AMOLED black)
- card:        #111111 / borders #262626
- muted:       #1A1A1A · secondary text #A3A3A3 (contrast ≥4.5:1 on bg)
- accent/CTA:  #F59E0B amber, text #000000 · focus ring amber
- SAFE tag:    #38BDF8 sky (text label always present) · freed count amber #FBBF24
- danger:      #B91C1C / #EF4444
- careful:     #F59E0B (always paired with text label, never color alone)

### Typography
- UI: Segoe UI / system sans, 15px base, weights 400/600/700
- Data (package names): Consolas/monospace, 11px — subject-grounded (ADB/developer vernacular)
- Hero numbers: 28px bold

## Patterns

### Button Primary
- Height: 44px · Radius: 8px · Padding: 12px 24px · Usage: Scan, primary actions

### Button Default
- Height: 44px · Radius: 8px · Border: 1px #475569 · Visible 2px white focus ring

### Button Danger
- Height: 44px · Background #B91C1C · Usage: Remove Selected (only after confirm dialog)

### Card Default
- Background #1B2336 · Border 1px #475569 · Radius: 12px · Padding: 16px

### Hero Card (the one bold element)
- Left accent bar 6px green · Big waste count + GB · Animated freed-space count-up on completion (motion answers user action)

### Table (dense, virtualized)
- Row height 36px · Checkbox col 38px · Package column monospace muted
- Tags: SAFE green text / CAREFUL amber / KEEP red — text + color, never color alone
- App column: generated initial-avatar icon (no emoji icons)

### Feedback
- Inline errors next to the action (connect warnings under device card)
- Backup confirmation before destructive action; Restore always visible when backups exist
- Keyboard: Ctrl+F search, Ctrl+Enter remove, visible focus on all controls
