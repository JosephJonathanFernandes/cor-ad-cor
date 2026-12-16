"""Traditional Catholic litanies for the prayer treasury."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Litany:
    """A traditional litany with opening invocations, petitions, and a closing prayer."""

    slug: str
    title: str
    description: str
    opening: tuple[str, ...]
    invocations: tuple[str, ...]
    response: str
    closing: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_LITANIES: tuple[Litany, ...] = (
    Litany(
        slug="loreto",
        title="Litany of Loreto",
        description="The ancient litany in honor of the Blessed Virgin Mary.",
        opening=(
            "Lord, have mercy. Lord, have mercy.",
            "Christ, have mercy. Christ, have mercy.",
            "Lord, have mercy. Lord, have mercy.",
            "Christ, hear us. Christ, graciously hear us.",
            "God the Father of heaven, have mercy on us.",
            "God the Son, Redeemer of the world, have mercy on us.",
            "God the Holy Spirit, have mercy on us.",
            "Holy Trinity, one God, have mercy on us.",
        ),
        invocations=(
            "Holy Mary",
            "Holy Mother of God",
            "Holy Virgin of virgins",
            "Mother of Christ",
            "Mother of the Church",
            "Mother of divine grace",
            "Mother most pure",
            "Mother most chaste",
            "Mother inviolate",
            "Mother undefiled",
            "Mother most amiable",
            "Mother most admirable",
            "Mother of good counsel",
            "Mother of our Creator",
            "Mother of our Savior",
            "Virgin most prudent",
            "Virgin most venerable",
            "Virgin most renowned",
            "Virgin most powerful",
            "Virgin most merciful",
            "Virgin most faithful",
            "Mirror of justice",
            "Seat of wisdom",
            "Cause of our joy",
            "Spiritual vessel",
            "Vessel of honor",
            "Singular vessel of devotion",
            "Mystical rose",
            "Tower of David",
            "Tower of ivory",
            "House of gold",
            "Ark of the covenant",
            "Gate of heaven",
            "Morning star",
            "Health of the sick",
            "Refuge of sinners",
            "Comfort of migrants",
            "Solace of the afflicted",
            "Help of Christians",
            "Queen of Angels",
            "Queen of Patriarchs",
            "Queen of Prophets",
            "Queen of Apostles",
            "Queen of Martyrs",
            "Queen of Confessors",
            "Queen of Virgins",
            "Queen of all Saints",
            "Queen conceived without original sin",
            "Queen assumed into heaven",
            "Queen of the most holy Rosary",
            "Queen of families",
            "Queen of peace",
        ),
        response="pray for us",
        closing=(
            "Pray for us, O holy Mother of God, that we may be made worthy of the promises "
            "of Christ. Grant, we pray, O Lord God, that we your servants may enjoy lasting "
            "health of mind and body, and by the glorious intercession of the Blessed Mary, "
            "ever Virgin, be delivered from present sorrow and enter into the joy of eternal "
            "happiness. Through Christ our Lord. Amen."
        ),
    ),
    Litany(
        slug="humility",
        title="Litany of Humility",
        description="A litany attributed to Servant of God Rafael Cardinal Merry del Val.",
        opening=("O Jesus, meek and humble of heart, hear me.",),
        invocations=(
            "From the desire of being esteemed, deliver me, Jesus.",
            "From the desire of being loved, deliver me, Jesus.",
            "From the desire of being extolled, deliver me, Jesus.",
            "From the desire of being honored, deliver me, Jesus.",
            "From the desire of being praised, deliver me, Jesus.",
            "From the desire of being preferred to others, deliver me, Jesus.",
            "From the desire of being consulted, deliver me, Jesus.",
            "From the desire of being approved, deliver me, Jesus.",
            "From the fear of being humiliated, deliver me, Jesus.",
            "From the fear of being despised, deliver me, Jesus.",
            "From the fear of suffering rebukes, deliver me, Jesus.",
            "From the fear of being calumniated, deliver me, Jesus.",
            "From the fear of being forgotten, deliver me, Jesus.",
            "From the fear of being ridiculed, deliver me, Jesus.",
            "From the fear of being wronged, deliver me, Jesus.",
            "From the fear of being suspected, deliver me, Jesus.",
            "That others may be loved more than I, Jesus, grant me the grace to desire it.",
            "That others may be esteemed more than I, Jesus, grant me the grace to desire it.",
            "That, in the opinion of the world, others may increase and I may decrease, Jesus, grant me the grace to desire it.",
            "That others may be chosen and I set aside, Jesus, grant me the grace to desire it.",
            "That others may be praised and I unnoticed, Jesus, grant me the grace to desire it.",
            "That others may be preferred to me in everything, Jesus, grant me the grace to desire it.",
            "That I may become as little children, Jesus, grant me the grace to desire it.",
        ),
        response="",
        closing="O Jesus, meek and humble of heart, make my heart like unto yours. Amen.",
    ),
)


def get_litanies() -> list[Litany]:
    """Return every litany in the treasury."""
    return list(_LITANIES)


def find_litany(slug: str) -> Litany | None:
    """Return one litany by slug, or None."""
    needle = slug.strip().lower()
    return next((litany for litany in _LITANIES if litany.slug == needle), None)
