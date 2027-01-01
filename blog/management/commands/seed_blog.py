"""
Management command to create a superuser and seed rich, realistic sample data.

Usage:
    python manage.py seed_blog
    python manage.py seed_blog --superuser-username admin --superuser-password secret123
"""
import io
import math
import random

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from blog.models import Category, Comment, Post, Tag

# Palette presets for generated editorial cover illustrations.
PALETTES = {
    'terracotta': ('#F3DFCF', '#C94B2C', '#1E3D34', '#F8EFE6', '#E89B5B'),
    'forest': ('#DDE9E2', '#2D5F50', '#D9753B', '#F4F1E8', '#8FBFA9'),
    'indigo': ('#E4E4F5', '#4B44C6', '#F2A33C', '#FAF8FF', '#8E88E8'),
    'ochre': ('#F7E8C8', '#C8881B', '#2B2622', '#FFF8EC', '#E5B75E'),
    'cyan': ('#D7EEF3', '#0F7289', '#E86A47', '#F2FAFC', '#6BB8C9'),
    'plum': ('#F4DFEC', '#A42D74', '#2A4D69', '#FDF5FA', '#D97FB6'),
    'sage': ('#E9EDE1', '#566B3B', '#D1683A', '#FBF9F3', '#A7B98B'),
    'espresso': ('#EFE1D5', '#3E2C23', '#D9633B', '#FAF3EC', '#B5896B'),
}


def hex_rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgba(value, alpha=255):
    return (*hex_rgb(value), alpha)


def make_cover_art(palette_key, motif, seed_num):
    """Render a bespoke abstract editorial illustration using Pillow."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    width, height = 1200, 760
    c_bg1, c_bg2, c_accent, c_light, c_mid = PALETTES.get(
        palette_key, PALETTES['terracotta']
    )

    # Diagonal smooth gradient background.
    big = max(width, height) * 2
    mask = Image.linear_gradient('L').resize((big, big)).rotate(28, resample=Image.BICUBIC)
    left = (big - width) // 2
    top = (big - height) // 2
    mask = mask.crop((left, top, left + width, top + height))
    base = Image.new('RGB', (width, height), hex_rgb(c_bg1))
    top_img = Image.new('RGB', (width, height), hex_rgb(c_bg2))
    img = Image.composite(top_img, base, mask).convert('RGBA')

    # Soft glowing radial light blobs.
    glow = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((650, -180, 1350, 520), fill=rgba(c_light, 150))
    gd.ellipse((-220, 380, 480, 1080), fill=rgba(c_mid, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    img = Image.alpha_composite(img, glow)

    # Crisp geometric art layer.
    art = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    rng = random.Random(seed_num)

    if motif == 'arches':
        # Concentric modern arches with warm sun disc.
        cx, base_y = 600, 700
        for i, radius in enumerate(range(480, 120, -60)):
            color = [c_light, c_accent, c_mid, c_bg1][i % 4]
            alpha = 215 if i % 2 == 0 else 170
            bbox = (cx - radius, base_y - 2 * radius, cx + radius, base_y)
            d.pieslice(bbox, 180, 360, fill=rgba(color, alpha))
        d.rectangle((cx - 150, base_y - 150, cx + 150, base_y), fill=rgba(c_bg1, 230))
        d.ellipse((cx - 95, base_y - 390, cx + 95, base_y - 200), fill=rgba(c_light, 245))

    elif motif == 'layers':
        # Stacked floating cards (software / systems metaphor).
        for i in range(4):
            offset = i * 52
            x0, y0 = 230 + offset, 110 + offset * 1.2
            x1, y1 = x0 + 520, y0 + 340
            fill_col = [c_light, c_bg1, c_accent, c_mid][i]
            alpha = 225 if i != 2 else 235
            d.rounded_rectangle(
                (x0, y0, x1, y1), radius=36, fill=rgba(fill_col, alpha),
                outline=rgba(c_light, 180), width=3,
            )
            if i in (1, 3):
                for bar in range(3):
                    by = y0 + 62 + bar * 70
                    d.rounded_rectangle(
                        (x0 + 48, by, x0 + 48 + (300 - bar * 55), by + 20),
                        radius=10, fill=rgba(c_accent if i == 1 else c_light, 190),
                    )

    elif motif == 'waves':
        # Flowing silk-like sine ribbons.
        for w_idx in range(7):
            pts = []
            amp = 65 + w_idx * 16
            phase = w_idx * 0.6
            for x in range(-40, width + 40, 12):
                y = 160 + w_idx * 72 + amp * math.sin((x / 210) + phase)
                pts.append((x, y))
            for x in range(width + 40, -40, -12):
                y = 260 + w_idx * 72 + amp * math.sin((x / 210) + phase)
                pts.append((x, y))
            col = [c_light, c_mid, c_accent, c_bg1][w_idx % 4]
            d.polygon(pts, fill=rgba(col, 145))

    elif motif == 'orbits':
        # Deep work / focus orbits.
        cx, cy = 620, 380
        d.ellipse((cx - 110, cy - 110, cx + 110, cy + 110), fill=rgba(c_accent, 235))
        for r in (190, 275, 360, 445):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=rgba(c_light, 165), width=3)
        for angle_deg, r, rad, col in [
            (30, 190, 24, c_light), (150, 275, 32, c_mid),
            (240, 360, 22, c_accent), (315, 445, 28, c_bg1),
        ]:
            a = math.radians(angle_deg)
            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            d.ellipse((px - rad, py - rad, px + rad, py + rad), fill=rgba(col, 245))
        # Subtle horizon line
        d.line((0, 650, width, 650), fill=rgba(c_light, 110), width=2)

    elif motif == 'mountains':
        # Layered mountain silhouettes under a large warm sun.
        d.ellipse((790, 105, 1030, 345), fill=rgba(c_light, 240))
        for layer, (y_base, col, alpha) in enumerate([
            (440, c_mid, 170), (530, c_accent, 210), (640, c_bg1, 240)
        ]):
            pts = [(0, height)]
            for x in range(0, width + 80, 80):
                peak = y_base - rng.randint(30, 170) - int(60 * math.sin(x / 180 + layer))
                pts.append((x, peak))
            pts.extend([(width, height)])
            d.polygon(pts, fill=rgba(col, alpha))
        # Small birds
        for bx, by in [(320, 180), (365, 155), (405, 195)]:
            d.arc((bx - 18, by, bx, by + 18), 200, 340, fill=rgba(c_bg1, 200), width=3)
            d.arc((bx, by, bx + 18, by + 18), 200, 340, fill=rgba(c_bg1, 200), width=3)

    elif motif == 'bauhaus':
        # Bold modernist geometric composition.
        d.rectangle((90, 110, 510, 650), fill=rgba(c_light, 225))
        d.pieslice((90, 110, 510, 530), 270, 90, fill=rgba(c_accent, 240))
        d.ellipse((450, 240, 770, 560), fill=rgba(c_bg1, 240))
        d.pieslice((600, 110, 1120, 630), 90, 270, fill=rgba(c_mid, 235))
        d.polygon([(740, 650), (960, 360), (1130, 650)], fill=rgba(c_accent, 225))
        d.ellipse((195, 480, 315, 600), fill=rgba(c_mid, 245))

    elif motif == 'columns':
        # Editorial bookshelf / typography rhythm.
        xs = 150
        heights = [470, 530, 420, 550, 480, 390, 510]
        cols = [c_light, c_accent, c_mid, c_bg1, c_light, c_mid, c_accent]
        for h, col in zip(heights, cols):
            w = rng.choice([85, 105, 125])
            y_top = 680 - h
            d.rounded_rectangle((xs, y_top, xs + w, 680), radius=14, fill=rgba(col, 230))
            d.line((xs + 18, y_top + 40, xs + w - 18, y_top + 40), fill=rgba(c_bg1, 150), width=5)
            d.line((xs + 18, y_top + 60, xs + w - 18, y_top + 60), fill=rgba(c_bg1, 150), width=3)
            xs += w + 24
        d.ellipse((860, 90, 1070, 300), fill=rgba(c_light, 235))
        d.line((100, 684, 1100, 684), fill=rgba(c_light, 200), width=4)

    else:  # 'grid'
        # Swiss typographic grid + bold geometric counterpoint.
        for gx in range(90, width - 60, 64):
            for gy in range(90, height - 60, 64):
                d.ellipse((gx - 4, gy - 4, gx + 4, gy + 4), fill=rgba(c_light, 150))
        d.ellipse((300, 120, 860, 680), fill=rgba(c_accent, 228))
        d.rectangle((140, 460, 1060, 545), fill=rgba(c_light, 240))
        d.polygon([(780, 90), (1080, 90), (1080, 390)], fill=rgba(c_bg1, 220))

    img = Image.alpha_composite(img, art)

    # Subtle paper grain so gradients never band and feel tactile.
    noise = Image.effect_noise((width, height), 22).convert('L')
    noise_rgb = Image.merge('RGB', (noise, noise, noise)).convert('RGBA')
    img = Image.blend(img, ImageChops.overlay(img, noise_rgb), 0.12)

    out = io.BytesIO()
    img.convert('RGB').save(out, format='JPEG', quality=90, optimize=True)
    out.seek(0)
    return out


CATEGORIES_DATA = [
    ('Design & Craft', 'design-craft'),
    ('Web Development', 'web-development'),
    ('Productivity', 'productivity'),
    ('Travel', 'travel'),
    ('Culture & Books', 'culture-books'),
    ('Creativity', 'creativity'),
]

TAGS_DATA = [
    'Django', 'Python', 'CSS', 'UX', 'Design Systems', 'Typography',
    'Deep Work', 'Habits', 'Slow Travel', 'Hiking', 'Fiction', 'Writing',
    'Creativity', 'Remote Work', 'Books', 'Minimalism', 'Web Development',
]


POSTS_DATA = [
    {
        'title': 'Designing for Calm: Why Quiet Interfaces Win in a Noisy Web',
        'slug': 'designing-for-calm-quiet-interfaces',
        'category': 'Design & Craft',
        'author': 'primary',
        'tags': ['UX', 'Design Systems', 'Typography', 'Minimalism'],
        'excerpt': 'The best digital experiences don’t shout for attention. They create space for thought, hierarchy for the eye, and confidence in every small interaction.',
        'palette': 'terracotta',
        'motif': 'arches',
        'days_ago': 1,
        'content': """Open a new tab today and count how many things compete for your attention before you have even read a single sentence. Banner carousels, pulsing notification badges, cookie walls, and popups begging for your email. For years, interface design has been treated as a volume contest. Yet the products we return to with genuine affection tend to feel remarkably quiet.

Calm design is not about removing personality or painting everything beige. It is about intentionality. When every element on a page is bold, underlined, and saturated, nothing stands out. Real visual hierarchy comes from contrast in scale, weight, and whitespace — not from shouting in five different colors at once.

## Whitespace is an active ingredient

Whitespace is often dismissed as empty area waiting to be filled. In practice, it is the pause between musical notes. Without it, rhythm collapses into noise. Generous margins tell the reader where a thought begins and ends. They give the eye a place to rest so that the next section feels inviting rather than exhausting.

> Good design is like a well-edited essay: every ornament has to earn its place, or it gets cut.

When we redesigned our reading templates around fewer colors, stronger typography, and softer elevation, average reading completion rose by nearly a third. Nothing about the prose changed. Only the room we built around it changed.

## Build a small, deliberate palette

Most enduring interfaces rely on three or four functional colors and do their expressive work with texture, photography, or a single signature accent:

- A warm neutral canvas that feels softer than pure white
- Deep ink tones for body copy instead of harsh absolute black
- One unmistakable accent color reserved for action and emphasis
- Muted secondary tones for metadata, captions, and quiet boundaries

Constraints like these force better decisions. Instead of reaching for a brighter shade when something needs emphasis, you start asking whether it deserves emphasis at all.

## Motion should whisper, not perform

Smooth transitions have their place. A card lifting slightly on hover or a gentle fade as content arrives helps orient the user. Trouble begins when animation becomes choreography the user never asked to watch. Keep durations short — between 150 and 300 milliseconds — and respect reduced-motion settings so that motion never becomes a barrier to reading.

In the end, calm interfaces respect a simple truth: people come to our pages to think, to learn, and occasionally to feel something. Our job is to clear the stage so the story can hold the light.""",
    },
    {
        'title': 'Building a Modern Blog with Django and SQLite: Simple Is a Superpower',
        'slug': 'building-modern-blog-django-sqlite',
        'category': 'Web Development',
        'author': 'maya',
        'tags': ['Django', 'Python', 'Web Development'],
        'excerpt': 'You don’t need microservices, a separate search cluster, and six managed databases to publish great writing. Here is why Django and SQLite remain a powerhouse pairing.',
        'palette': 'indigo',
        'motif': 'layers',
        'days_ago': 3,
        'content': """Every few months a new stack promises to make publishing on the web effortless. Then you open the tutorial and find yourself configuring edge functions, object storage buckets, a hosted Postgres instance, a caching layer, and four environment variables before writing a single line of prose.

There is a quieter, deeply satisfying alternative: Django with SQLite. It ships in one process, stores everything in a single portable file, and powers an extraordinary amount of the internet’s most dependable software.

## Why SQLite keeps surprising people

SQLite is often mistaken for a toy database because it lives inside a file. In reality, it is one of the most tested pieces of software ever written. For read-heavy applications like blogs, documentation sites, and personal journals, it is astonishingly fast.

- Zero network round-trips between application and database server
- Atomic file backups: copy the file and you have backed up the entire blog
- Full SQL support including indexes, transactions, and aggregate annotations
- Effortless local development that mirrors production behavior closely

> The best infrastructure is the infrastructure you understand completely and never have to page at 3 a.m.

## Let Django do the heavy lifting

Django’s built-in admin, authentication, forms, and ORM mean a feature-complete blog — categories, tags, comments with moderation, pagination, and search — takes a fraction of the code people expect.

Consider comment moderation. By defaulting is_approved to False on the model and filtering public queries to approved comments, you get a clean editorial workflow out of the box. Add a custom admin action to approve selected comments in bulk and suddenly moderation is a five-second task over morning coffee.

## Structure for clarity, not cleverness

Keep views focused and small. Use a custom QuerySet method like published() so nobody accidentally leaks drafts onto the homepage. Annotate comment counts in the database instead of looping over posts in templates, which eliminates the classic N+1 query trap before it starts.

Use select_related for foreign keys like author and category, and prefetch_related for many-to-many relations like tags. Together, those two methods keep a twenty-post page down to a handful of indexed queries.

When your blog outgrows SQLite — and many excellent sites never do — Django’s database-agnostic ORM makes the migration path clear. Until then, enjoy the luxury of shipping software that fits in a single folder and simply works.""",
    },
    {
        'title': 'CSS That Ages Well: Variables, Semantic Structure, and Restraint',
        'slug': 'css-that-ages-well-variables-restraint',
        'category': 'Web Development',
        'author': 'primary',
        'tags': ['CSS', 'Design Systems', 'UX'],
        'excerpt': 'Utility classes are handy, but a well-crafted design-token system in vanilla CSS can stay readable and adaptable for a decade.',
        'palette': 'cyan',
        'motif': 'grid',
        'days_ago': 5,
        'content': """Stylesheets rarely break all at once. They erode. A new breakpoint here, a slightly brighter blue there, an !important added on a Friday afternoon because a deadline was an hour away. Two years later, changing a button color requires an archaeological dig.

The antidote is not a heavier framework. It is a small, principled set of CSS custom properties paired with semantic class names that describe what things are, not what they look like on a Tuesday.

## Start with tokens that mean something

Design tokens are the vocabulary of your interface. Instead of naming a variable --blue-500 and using it everywhere, name variables after their role:

- --bg, --surface, and --surface-muted for the layers of your canvas
- --ink, --ink-soft, and --muted for typographic hierarchy
- --accent and --accent-soft for interactive emphasis
- --line for borders that divide without shouting

Once your palette lives in roles, dark mode becomes a thirty-line override instead of a rewrite. Toggle a data-theme attribute on the root element and every surface, shadow, and text color shifts together in harmony.

> A design system is not a collection of components. It is a collection of decisions that don’t need to be made twice.

## Write layout in Grid and Flexbox, and trust the browser

Modern CSS layout is remarkably expressive. A card grid that adapts from three columns to one no longer needs media queries at every breakpoint. With repeat(auto-fit, minmax(260px, 1fr)) and a sensible gap, the browser handles fluid reflow on its own.

Combine that with container-relative spacing using clamp() and your typography breathes naturally across phone, tablet, and widescreen displays. Fewer magic numbers mean fewer surprises when content length inevitably varies from the mockup.

## Motion, focus, and accessibility are part of the craft

Beautiful stylesheets pay attention to the states people forget: keyboard focus rings that are clearly visible, hover states paired with focus-visible, and prefers-reduced-motion media queries. These details cost a handful of lines of CSS and make the difference between a page that merely looks polished and one that feels cared for.""",
    },
    {
        'title': 'Deep Work in Small Pockets: Reclaiming Your Morning Hours',
        'slug': 'deep-work-in-small-pockets',
        'category': 'Productivity',
        'author': 'maya',
        'tags': ['Deep Work', 'Habits', 'Remote Work'],
        'excerpt': 'You don’t need a cabin in the woods or four uninterrupted hours. A consistent ninety-minute morning ritual can change the trajectory of your creative work.',
        'palette': 'forest',
        'motif': 'orbits',
        'days_ago': 8,
        'content': """Most advice about deep work assumes a life of wide-open calendars. Block four hours, they say. Turn off the world. For anyone balancing a day job, family responsibilities, or a team spread across time zones, four clear hours can feel like a fairy tale.

Yet some of the most prolific writers, programmers, and researchers in history worked in compact windows. What mattered was not the length of the window, but the quality of attention inside it.

## The ninety-minute anchor

Ninety minutes is long enough to cross the initial hump of resistance and reach a genuine flow state, yet short enough to fit before most inboxes wake up. Pick a start time you can protect four days a week, and make the ritual surrounding it almost boringly predictable.

- Prepare your single target task the night before, written on paper in one sentence
- Leave your phone in another room — not face down on the desk, physically elsewhere
- Open only the two or three tools required for that task, nothing else
- Stop mid-sentence when the timer ends so tomorrow’s starting point is obvious

Stopping mid-sentence is an old Hemingway trick, and it works as well for code as it does for prose. When you already know what line comes next, starting the next morning requires almost zero willpower.

## Protect your attention from fake urgency

Most notifications are requests for someone else’s priorities to become your priorities. That does not make them malicious, but it does make them expensive. Context switching carries a cognitive residue: part of your mind stays stuck on the message you just read, even after you return to your editor.

> Attention is the rarest and purest form of generosity — especially toward your own unfinished ideas.

Try batching communication into two or three scheduled windows after your morning anchor. Tell colleagues when you are reachable. You will discover that very little marked “urgent” truly cannot wait two hours, and your teammates quickly learn when to expect thoughtful, complete responses from you.

## Measure weeks, not single days

Some mornings the words will refuse to come. A consistent practice is not a streak that breaks when life happens; it is a default you return to without drama. Track how many mornings you showed up each month rather than judging yourself by any single session. Over a season, those small pockets compound into books drafted, products shipped, and skills deepened.""",
    },
    {
        'title': 'Notes from the Algarve: A Slow Travel Diary Along the Atlantic Coast',
        'slug': 'notes-from-the-algarve-slow-travel-diary',
        'category': 'Travel',
        'author': 'primary',
        'tags': ['Slow Travel', 'Hiking', 'Minimalism'],
        'excerpt': 'Three towns, one battered paperback, and miles of limestone cliffs. What happens when you stop collecting sights and start paying attention to a place.',
        'palette': 'ochre',
        'motif': 'mountains',
        'days_ago': 12,
        'content': """On my first trip to the Algarve ten years ago, I rented a car and tried to see eleven beaches in five days. By the last morning I could barely remember which turquoise cove belonged to which parking lot. I had photographs of everything and memories of almost nothing.

This spring I went back with a different rule: no more than three bases, no alarm clocks, and no day spent in a car unless it was going somewhere delicious for lunch.

## Lagos before breakfast

At seven in the morning, before the day-trip boats leave the marina, Lagos belongs to the fishermen and the cats. The old town’s cobbled lanes hold the cool of the night. I walked the same short loop along the walls to the cliffs at Ponta da Piedade three mornings in a row, and each morning the light rearranged the ochre rock into a different painting.

> Travel gets richer the moment you stop treating a place as a checklist and start letting it change your rhythm.

One morning an elderly woman sweeping her doorstep pointed me down an unmarked stairway to a tiny cove that wasn’t in my guidebook. We stayed for two hours. There were six people on the sand, a man reading in a striped hat, and the sound of small waves polishing limestone pebbles.

## Walking the coastal trail instead of driving it

The Fishermen’s Trail hugs the cliffs west of Lagos with views that make cars feel like cages. You walk past wild fennel, sea thrift clinging to rock ledges, and storks nesting on weathered sea stacks.

- Carry more water than you think you need; Atlantic wind hides how hot the sun is
- Wear trail shoes rather than sandals — the limestone crumbles into sharp gravel
- Start early and aim for a seaside village lunch rather than a loop back to your car

Halfway along one stretch we passed a shepherd moving his flock along an inland track, bells clanking softly above the crash of surf below. It is impossible to rush past a moment like that without feeling slightly foolish for ever having hurried.

## Bringing the pace home

Slow travel is really just practice for paying attention. The souvenir I brought home was not a ceramic tile or a bottle of olive oil, though I bought both. It was the habit of one long, unhurried morning walk before looking at a screen — a habit that travels surprisingly well in a carry-on suitcase.""",
    },
    {
        'title': 'Five Novels That Changed How I Think About Time',
        'slug': 'five-novels-that-changed-how-i-think-about-time',
        'category': 'Culture & Books',
        'author': 'maya',
        'tags': ['Fiction', 'Books', 'Writing'],
        'excerpt': 'Great fiction bends chronology until something invisible becomes visible. These five books reshaped my sense of memory, duration, and what a story can hold.',
        'palette': 'plum',
        'motif': 'columns',
        'days_ago': 16,
        'content': """Non-fiction tells us how time works; novels let us feel how time is lived. A well-made paragraph can stretch ten seconds across five pages, or leap twenty years between two sentences without losing our hand.

Over the past few years I kept returning to five novels that handle time not as a straight line, but as a landscape — something characters climb, circle back to, and sometimes get lost inside.

## One Hundred Years of Solitude — Gabriel García Márquez

Macondo’s days repeat like seasons in a dream. Names return across generations until history feels less like progress and more like a family tendency. Reading it slowly taught me that repetition in life is rarely exact: each cycle carries a slightly different inflection of hope or grief.

## The Overstory — Richard Powers

Powers writes on tree time. A chestnut tree that takes two centuries to live and die forces human drama to shrink to its proper size. After finishing it, I found myself noticing the ginkgo outside my window with new patience.

## Beloved — Toni Morrison

In Morrison’s hands, the past is not behind us; it is a physical presence sharing the room. The novel’s non-linear structure is not an experiment for its own sake — it mirrors how trauma and memory actually surface, arriving in fragments when a person is finally safe enough to remember.

## The Remains of the Day — Kazuo Ishiguro

Few novels capture regret as quietly. Stevens drives through the English countryside for a few days in 1956, and every hedgerow triggers a recollection from the thirties. The entire book is an argument that what we choose not to say shapes a life as powerfully as what we do.

## The Midnight Library — Matt Haig

A gentler, more speculative book, and a useful counterweight to the heavier classics on this list. Its premise — a library of lives you might have lived — asks a disarming question: how much of our suffering over time comes from mourning the unlived branches rather than tending the tree we actually have?

> We read novels to rehearse other lives, and sometimes discover that our own was the one asking for our attention.

If you read one this month, read it slowly. Leave your phone in another room and give yourself the luxury of forgetting what time it is.""",
    },
    {
        'title': 'Side Projects Without Burnout: A Gardener’s Approach to Code',
        'slug': 'side-projects-without-burnout-gardeners-approach',
        'category': 'Creativity',
        'author': 'primary',
        'tags': ['Creativity', 'Python', 'Habits'],
        'excerpt': 'Factory metaphors turn side projects into second jobs. Gardening metaphors leave room for seasons, pruning, and slow growth.',
        'palette': 'sage',
        'motif': 'waves',
        'days_ago': 21,
        'content': """We talk about side projects using the language of industry: ship fast, scale, grind, crush milestones. Then we wonder why a hobby that was supposed to delight us starts feeling like an unpaid second job with an angry manager who happens to live inside our own head.

Gardeners think differently. A gardener plants several things knowing some will thrive and some will quietly fail. Nothing is a moral verdict. You water consistently, prune what has stopped serving the whole, and accept that winter is part of the cycle.

## Plant small seeds with tiny feedback loops

The projects that survive are almost never the ones with a twelve-month roadmap. They are the ones small enough to be satisfying in an evening. A tiny script that organizes your photos. A static page that tracks the birds visiting your balcony. A small library that solves one annoying problem you actually have.

Because you use it yourself, feedback arrives immediately. There is no gap between maker and user in which anxiety grows unchecked.

## Prune ruthlessly and without guilt

Every mature garden needs pruning, and every sustainable side project needs features deleted. If a feature exists only because you imagine an imaginary future user might ask for it, cut it. If a dependency is making simple things complicated, replace it with twenty lines of plain Python.

> A side project you still enjoy in year three beats a grand vision abandoned in month two.

## Let seasons happen

You will have months where the project is all you think about and months where you barely open the repository. That is not failure; that is how creative energy behaves. Write a short README note to your future self explaining where things stand before a quiet season starts. Future-you will return with gratitude instead of dread.

When you treat code like a garden rather than a factory, maintenance stops feeling like a burden and starts feeling like tending something alive.""",
    },
    {
        'title': 'Typography on the Web: Pairing Serif and Sans Like a Magazine Editor',
        'slug': 'web-typography-pairing-serif-and-sans',
        'category': 'Design & Craft',
        'author': 'maya',
        'tags': ['Typography', 'UX', 'CSS'],
        'excerpt': 'Typefaces are voices on the page. Pair a characterful display serif with a crisp geometric sans and even simple words start to sound intentional.',
        'palette': 'espresso',
        'motif': 'bauhaus',
        'days_ago': 27,
        'content': """Before a reader understands a single word of your article, they have already heard its tone of voice. Typography is that voice. The same sentence set in a crisp grotesque and in a high-contrast serif reads like two different speakers — one crisp and technical, the other warm and considered.

Editorial designers have known for a century what web designers sometimes overlook: contrast between two well-chosen typefaces creates energy that neither typeface generates alone.

## Give each typeface a clear job

The classic pairing rule is simple: choose a serif with personality for headlines and a highly legible sans-serif for body copy and interface controls. The serif brings texture, rhythm, and editorial gravity. The sans keeps navigation, buttons, dates, and captions clean and effortless to scan at small sizes.

- Display serif for h1 and h2 titles, used sparingly and with tight letter-spacing
- Clean sans for body text at 17–19px with a generous line-height around 1.7
- Small caps or tracked-out uppercase labels for eyebrows and metadata, kept very short

## Watch line length and vertical rhythm

Even the finest typeface fails when set across a 140-character line. Aim for 60 to 75 characters per line for article prose by constraining the text container rather than the font size. Pair that with consistent vertical spacing between headings and paragraphs so sections feel grouped naturally by proximity.

> Type is what meaning looks like — choose it with the care you give your sentences.

## Load web fonts politely

Typography cannot feel modern if it stutters. Preconnect to font origins, request only the weights you actually use, and always specify a sensible fallback stack so text renders instantly while web fonts load. Performance is part of typography: a fast-rendering Georgia fallback beats a blocked page every time.

When type is doing its job well, nobody compliments the font. They simply tell you the article was a pleasure to read.""",
    },
]


COMMENTS_DATA = [
    ('Sofia Laurent', 'sofia@example.com', 'designing-for-calm-quiet-interfaces', True,
     'The section on whitespace being an active ingredient really landed. Our team has been adding borders around everything instead of trusting spacing, and your examples made me rethink our next design review.'),
    ('Devon Brooks', 'devon@example.com', 'designing-for-calm-quiet-interfaces', True,
     'Would love a follow-up on how you measure reading completion in practice. Those numbers give the argument real weight.'),
    ('Priya Nair', 'priya@example.com', 'building-modern-blog-django-sqlite', True,
     'Currently migrating a tiny newsletter site from a complicated headless setup back to plain Django + SQLite. This post felt like permission to keep things simple!'),
    ('Marcus Lee', 'marcus@example.com', 'building-modern-blog-django-sqlite', True,
     'select_related + prefetch_related + Count annotations is such an underrated trio. Clean architecture without extra dependencies.'),
    ('Hannah Lindqvist', 'hannah@example.com', 'css-that-ages-well-variables-restraint', True,
     'Naming tokens by role (--ink, --surface) rather than hue changed how maintainable our stylesheets are. Dark mode went from a two-week project to an afternoon.'),
    ('Tomasz Nowak', 'tomasz@example.com', 'deep-work-in-small-pockets', True,
     'Stopping mid-sentence has genuinely transformed my mornings. Future-me always knows exactly what to write next.'),
    ('Elena Rossi', 'elena@example.com', 'deep-work-in-small-pockets', True,
     'As a parent of two, hearing that ninety focused minutes beats a mythical four-hour block is deeply encouraging. Trying the paper target note tonight.'),
    ('James Okafor', 'james@example.com', 'notes-from-the-algarve-slow-travel-diary', True,
     'The Fishermen’s Trail is spectacular — your advice about starting early and wearing real trail shoes is spot on. Lagos at 7am is pure magic.'),
    ('Claire Dubois', 'claire@example.com', 'five-novels-that-changed-how-i-think-about-time', True,
     'Lovely list. Ishiguro’s restraint in Remains of the Day stays with you for years. Adding The Overstory to my autumn stack.'),
    ('Noah Bennett', 'noah@example.com', 'side-projects-without-burnout-gardeners-approach', True,
     'Writing a note to future-you in the README before a quiet season is such practical wisdom. I just found a three-year-old note in one of my repos and smiled.'),
    ('Aisha Rahman', 'aisha@example.com', 'web-typography-pairing-serif-and-sans', True,
     'Fraunces with a clean geometric sans is one of my favorite pairings too. Line length advice is gold — 65 characters makes such a difference.'),
    ('Lucas Meyer', 'lucas@example.com', 'css-that-ages-well-variables-restraint', True,
     'clamp() for type sizes plus Grid minmax() removed nearly all of our awkward intermediate media queries.'),
    # Pending comments so moderation dashboard has items to review immediately
    ('Grace Kim', 'grace@example.com', 'building-modern-blog-django-sqlite', False,
     'Thanks for sharing this! Do you have tips for backing up SQLite automatically when deploying on a small VPS?'),
    ('Oliver Smith', 'oliver@example.com', 'designing-for-calm-quiet-interfaces', False,
     'Beautifully written. Could you share the font pairing you used for headings here?'),
    ('Fatima Zahra', 'fatima@example.com', 'notes-from-the-algarve-slow-travel-diary', False,
     'Planning a trip there in October — is the coastal trail still comfortable in the shoulder season?'),
]


class Command(BaseCommand):
    help = 'Create a superuser and seed categories, tags, posts, cover art, and comments.'

    def add_arguments(self, parser):
        parser.add_argument('--superuser-username', default='admin', help='Superuser username (default: admin)')
        parser.add_argument('--superuser-email', default='admin@example.com', help='Superuser email')
        parser.add_argument('--superuser-password', default='admin12345', help='Superuser password (default: admin12345)')

    def handle(self, *args, **options):
        User = get_user_model()

        # 1. Superuser and secondary author.
        username = options['superuser_username']
        password = options['superuser_password']
        email = options['superuser_email']

        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': email, 'is_staff': True, 'is_superuser': True},
        )
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        if not user.first_name:
            user.first_name = 'Alex'
            user.last_name = 'Morgan'
        user.set_password(password)
        user.save()

        maya, _ = User.objects.get_or_create(
            username='maya',
            defaults={
                'email': 'maya@example.com',
                'first_name': 'Maya',
                'last_name': 'Chen',
                'is_staff': True,
            },
        )
        maya.first_name = 'Maya'
        maya.last_name = 'Chen'
        maya.save()

        authors = {'primary': user, 'maya': maya}
        self.stdout.write(self.style.SUCCESS(f'Superuser ready: {username}'))

        # 2. Categories and tags.
        categories = {}
        for name, slug in CATEGORIES_DATA:
            obj, _ = Category.objects.update_or_create(
                slug=slug, defaults={'name': name}
            )
            categories[name] = obj

        tags = {}
        for name in TAGS_DATA:
            obj, _ = Tag.objects.get_or_create(name=name)
            tags[name] = obj

        self.stdout.write(self.style.SUCCESS(
            f'Categories ({len(categories)}) and tags ({len(tags)}) ready.'
        ))

        # 3. Posts with generated editorial cover art.
        now = timezone.now()
        posts = {}
        for idx, data in enumerate(POSTS_DATA, start=1):
            post, created = Post.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'title': data['title'],
                    'author': authors[data['author']],
                    'category': categories[data['category']],
                    'excerpt': data['excerpt'],
                    'content': data['content'],
                    'is_published': True,
                },
            )
            post.tags.set([tags[t] for t in data['tags']])

            created_dt = now - timezone.timedelta(days=data['days_ago'], hours=idx)
            Post.objects.filter(pk=post.pk).update(created_at=created_dt, updated_at=created_dt)

            if not post.cover_image:
                img_bytes = make_cover_art(data['palette'], data['motif'], seed_num=idx * 17)
                post.cover_image.save(
                    f"{data['slug']}.jpg",
                    ContentFile(img_bytes.read()),
                    save=True,
                )

            posts[data['slug']] = post

        self.stdout.write(self.style.SUCCESS(f'{len(posts)} posts ready with cover images.'))

        # 4. Comments (idempotent by post/name/body).
        base_comment_time = now - timezone.timedelta(days=1, hours=2)
        comment_created = 0
        for idx, (name, cemail, post_slug, approved, body) in enumerate(COMMENTS_DATA):
            post = posts[post_slug]
            obj, created = Comment.objects.get_or_create(
                post=post,
                name=name,
                body=body,
                defaults={
                    'email': cemail,
                    'is_approved': approved,
                },
            )
            if created:
                comment_created += 1
            Comment.objects.filter(pk=obj.pk).update(
                created_at=base_comment_time + timezone.timedelta(hours=idx * 5)
            )

        total_comments = Comment.objects.count()
        pending_count = Comment.objects.filter(is_approved=False).count()
        self.stdout.write(self.style.SUCCESS(
            f'Comments ready: {total_comments} total ({pending_count} awaiting approval).'
        ))

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 58))
        self.stdout.write(self.style.SUCCESS(' Inkwell blog seeded successfully!'))
        self.stdout.write(self.style.SUCCESS('=' * 58))
        self.stdout.write(f'  Homepage : http://127.0.0.1:8000/')
        self.stdout.write(f'  Dashboard: http://127.0.0.1:8000/dashboard/')
        self.stdout.write(f'  Admin    : http://127.0.0.1:8000/admin/')
        self.stdout.write(f'  Username : {username}')
        self.stdout.write(f'  Password : {password}')
        self.stdout.write(self.style.SUCCESS('=' * 58))
