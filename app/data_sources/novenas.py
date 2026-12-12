"""Curated nine-day novena templates with a daily focus for each day."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class NovenaTemplate:
    """A ready-to-start novena with a prayer and nine daily intentions."""

    id: str
    title: str
    description: str
    prayer: str
    daily_intentions: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_TEMPLATES: tuple[NovenaTemplate, ...] = (
    NovenaTemplate(
        id="divine-mercy",
        title="Divine Mercy Novena",
        description="Nine days of trust in the mercy of Christ, traditionally begun on Good Friday.",
        prayer=(
            "Most Merciful Jesus, whose Heart is love itself, I trust in you. On this day of the "
            "novena I bring before you the whole world and every soul you place on my heart. For "
            "the sake of your sorrowful Passion, have mercy on us and on the whole world."
        ),
        daily_intentions=(
            "All mankind, especially sinners",
            "Priests, religious, and all who proclaim your mercy",
            "The devout and faithful",
            "Those who do not yet know you",
            "Our separated brothers and sisters",
            "Humble and childlike souls",
            "Souls who venerate and glorify your mercy",
            "Souls detained in purgatory",
            "Souls who have grown lukewarm",
        ),
    ),
    NovenaTemplate(
        id="holy-spirit",
        title="Novena to the Holy Spirit",
        description="Nine days asking for the gifts and fruits of the Holy Spirit.",
        prayer=(
            "Come, Holy Spirit, fill the hearts of your faithful and kindle in them the fire of "
            "your love. Send forth your Spirit and they shall be created, and you shall renew the "
            "face of the earth."
        ),
        daily_intentions=(
            "For the fruit of charity",
            "For the fruit of joy",
            "For the fruit of peace",
            "For the fruit of patience",
            "For the fruit of kindness",
            "For the fruit of goodness",
            "For the fruit of faithfulness",
            "For the fruit of gentleness",
            "For the fruit of self-control",
        ),
    ),
    NovenaTemplate(
        id="undoer-of-knots",
        title="Novena to Our Lady, Undoer of Knots",
        description="Nine days entrusting a tangled situation to Mary, who presents it to Jesus.",
        prayer=(
            "Mary, Undoer of Knots, you stand with your Son and untangle the knots of our lives. "
            "Take this knot from my hands and present it to Jesus with your own. I trust in your "
            "motherly care."
        ),
        daily_intentions=(
            "For trust when I cannot see the way",
            "For the knots in my family",
            "For healing in body or mind",
            "For peace in my work",
            "For the grace to forgive",
            "For freedom from fear",
            "For a decision I am afraid to make",
            "For a wounded relationship",
            "For hope that does not disappoint",
        ),
    ),
    NovenaTemplate(
        id="st-michael",
        title="Novena to Saint Michael the Archangel",
        description="Nine days under the protection of the heavenly host.",
        prayer=(
            "Saint Michael the Archangel, defend us in battle. Be our protection against the "
            "wickedness and snares of the devil. May God rebuke him, we humbly pray, and do thou, "
            "O Prince of the heavenly host, by the power of God, cast into hell Satan and all the "
            "evil spirits who prowl about the world seeking the ruin of souls. Amen."
        ),
        daily_intentions=(
            "For protection from evil",
            "For courage in temptation",
            "For purity of heart",
            "For the protection of my family",
            "For love of the truth",
            "For the Church and her ministers",
            "For the dying",
            "For the oppressed and the persecuted",
            "For perseverance to the end",
        ),
    ),
)


def novena_templates() -> list[NovenaTemplate]:
    """Return the curated novena templates."""
    return list(_TEMPLATES)
