# YouTube channel allowlist

Source of truth for which YouTube channels the `/vicaya` skill trusts, treats
provisionally, or filters out. Edited by hand; parsed by
`tools/research_sources.py::load_channel_allowlist`.

## Format

```
## trusted
- Display Name
- Display Name | UCxxxxxxxxxxxxxxxxxxxxxx

## probationary
- ...

## excluded
- ...
```

- One channel per line, prefixed with `- ` (Markdown bullet).
- Channel ID (the stable `UC…` part of the URL) is optional but recommended,
  since display names can change. Separate name and ID with a single ` | `.
- Tier matching is case-insensitive on name; exact on ID. If entries in several tiers match, excluded wins, then trusted.
- Unknown headings are ignored.

## Tier semantics

- **trusted** — proven good across multiple research runs. Quotes from these
  channels may be used with normal care (still: never quote Pāḷi from
  auto-captions). New entries here require concrete evidence noted in a run
  reflection.
- **probationary** — surfaced in searches, not yet evaluated, OR seen and
  judged fine but not yet validated across topics. **Default tier for any new
  channel.** Pass through unfiltered.
- **excluded** — known noise (AI-narrated, clickbait, off-topic, low-quality
  summaries). Filtered out of results. Promotion to exclusion requires
  concrete evidence noted in a run reflection — never exclude on hunch.

## Maintenance

After every research run, the reflection template prompts: "which channels
seen this run worth promoting / demoting?" Apply those decisions here.
Prune dead links periodically.

---

## trusted
- The International Focusing Institute | UCoGOMxiLAiiEtawyl_d1KIQ
- Mind & Life Institute
- Āgama Research Group
- Abhayagiri | UCFAuQ5fmYYVv5_Dim0EQpVA
- Buddhist Insights @ Empty Cloud
- Bhikkhu Dhammānanda
- Yuttadhammo Bhikkhu
- Doug's Dharma | UCPIyEJzvW7SsbiIrooixjNA
- Amaravati Buddhist Monastery | UCsgmmAelfZ2kfXZ08xlHpDw
- Guru Viking
- Yongey Mingyur Rinpoche
- Ajahn Anan Dhamma
- Ajahn Punnadhammo
- Buddhist Society of Western Australia | UC6M_EhnSSdTG_SXUp6IAWmQ
- Al Jazeera English
- ThePrint
- The Quint
- TibetTV
- Dalai Lama
- Karmapa
- Root Institute for Wisdom Culture
- Tushita Meditation Centre
- Hillside Hermitage
- Dharma Records | UC4CU4JYXOBuajkR-McMjJtg

## probationary
- Pure Land Buddhism
- Plum Village App
- PBC YouTube
- Pema Chodron Foundation
- Clear Mountain Monastery Project
- Candana Bhikkhu
- Jansen Stovicek
- Lotus Lift
- TWIM - Dhamma Sukha Meditation Center
- Sutta Meditation Series
- Learning Buddhism in English with Dhammadharani
- Plum Village App
- Dharma robe
- Wisdom Park
- Theravada Buddhism Learning
- Culture Exchange Blog
- Buddha Tube
- Mind Podcast (Buddhism)
- Awaken Consciousness
- Regain Awareness
- Ego (buddhism podcast)
- Buddha Speaks
- Buddha's Wisdom
- Buddhism Podcast
- Dalai Lama & Laurence Freeman dialogues
- Patisota
- Anukampa Bhikkhuni Project
- Aggacara Intl College, Edu and Meditation Ctr
- WBCS Pali Optional
- Learn Pali
- Dhamma USA
- The Buddhist Society
- Buddhism With Bhante Subhuti
- The Stream Seeker
- Sutta Workshops by Āyasmā Aggacitta
- Be Here Now Network
- Saddharmawahini
- Won Buddhism Now
- SEEKER TO SEEKER
# added 2026-09-28 (jhana-meditation-subjects run) — seen but not content-assessed
- Beth Upton
- Buddhist Geeks
- Mingalar MaungMe
- Sayalay Dipankara
- Everyday Meditations
- Friends Of Sasana
- Dhamma Gyan With Kavita
- MagickFreq Spiritual
- The truth of Life
- Kolam Teratai
- London Buddhist Videos
- Dhammanet
- Integrating Presence
- Wikipedia Fan

- Non-Duality with Syed & Kyle
- wonkmonk
- Einzelgänger
- James Flynn
- Kallipolis Radio
- Pursuit of Wonder
- Unfiltered Philosophy
- Sage Studies
- AudioBuddha
- RKINABuddhism
- Tony Talks Back: Philosophy
- Buddhism Simplified
- Dhamma Warrior
- siakkeelow
- Wise Studies
- 1983dukkha
- Samaneri Jayasāra
- Dhamma Essence
- Lotus Whisper
- Bhikkhu Samahita
- Maggasekha
- Unlocking Buddhism
- Dhamma Gems
- Dhamma Chakra Wheel of the Dharma
- Metta Vipassana Way
- Talks by Delson Armstrong
- Freedom thru Buddhism

## excluded
- CRYSTAL
- Dr. Mindfulness
- TINGLING NIRVANA
- Meditation and Neuroscience
- Sama Meditation & Stories
