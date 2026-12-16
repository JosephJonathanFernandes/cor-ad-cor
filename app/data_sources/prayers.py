"""Classic Catholic Prayer Treasury for offline, instant prayerful grounding."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CatholicPrayer:
    """A traditional Catholic prayer categorized by moment of the day or need."""

    slug: str
    title: str
    moment: str
    attribution: str
    text: str
    latin_text: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


PRAYER_TREASURY: list[CatholicPrayer] = [
    CatholicPrayer(
        slug="sign-of-the-cross",
        title="Sign of the Cross",
        moment="core",
        attribution="Traditional Catholic Prayer",
        text="In the name of the Father, and of the Son, and of the Holy Spirit. Amen.",
        latin_text="In nomine Patris, et Filii, et Spiritus Sancti. Amen.",
    ),
    CatholicPrayer(
        slug="our-father",
        title="Our Father",
        moment="core",
        attribution="Matthew 6:9-13",
        text=(
            "Our Father, who art in heaven, hallowed be thy name; thy kingdom come; thy will be "
            "done on earth as it is in heaven. Give us this day our daily bread; and forgive us "
            "our trespasses as we forgive those who trespass against us; and lead us not into "
            "temptation, but deliver us from evil. Amen."
        ),
        latin_text=(
            "Pater noster, qui es in caelis, sanctificetur nomen tuum; adveniat regnum tuum; "
            "fiat voluntas tua, sicut in caelo et in terra. Panem nostrum cotidianum da nobis "
            "hodie; et dimitte nobis debita nostra, sicut et nos dimittimus debitoribus nostris; "
            "et ne nos inducas in tentationem; sed libera nos a malo. Amen."
        ),
    ),
    CatholicPrayer(
        slug="hail-mary",
        title="Hail Mary",
        moment="core",
        attribution="Luke 1:28, 42; Traditional",
        text=(
            "Hail Mary, full of grace, the Lord is with thee. Blessed art thou among women, and "
            "blessed is the fruit of thy womb, Jesus. Holy Mary, Mother of God, pray for us "
            "sinners, now and at the hour of our death. Amen."
        ),
        latin_text=(
            "Ave Maria, gratia plena, Dominus tecum. Benedicta tu in mulieribus, et benedictus "
            "fructus ventris tui, Iesus. Sancta Maria, Mater Dei, ora pro nobis peccatoribus, "
            "nunc et in hora mortis nostrae. Amen."
        ),
    ),
    CatholicPrayer(
        slug="glory-be",
        title="Glory Be",
        moment="core",
        attribution="Traditional Doxology",
        text=(
            "Glory be to the Father, and to the Son, and to the Holy Spirit. As it was in the "
            "beginning, is now, and ever shall be, world without end. Amen."
        ),
        latin_text=(
            "Gloria Patri, et Filio, et Spiritui Sancto. Sicut erat in principio, et nunc, et "
            "semper, et in saecula saeculorum. Amen."
        ),
    ),
    CatholicPrayer(
        slug="apostles-creed",
        title="Apostles' Creed",
        moment="core",
        attribution="Symbolum Apostolorum",
        text=(
            "I believe in God, the Father almighty, Creator of heaven and earth, and in Jesus "
            "Christ, his only Son, our Lord, who was conceived by the Holy Spirit, born of the "
            "Virgin Mary, suffered under Pontius Pilate, was crucified, died and was buried; he "
            "descended into hell; on the third day he rose again from the dead; he ascended into "
            "heaven, and is seated at the right hand of God the Father almighty; from there he "
            "will come to judge the living and the dead. I believe in the Holy Spirit, the holy "
            "catholic Church, the communion of saints, the forgiveness of sins, the resurrection "
            "of the body, and life everlasting. Amen."
        ),
        latin_text=(
            "Credo in Deum Patrem omnipotentem, creatorem caeli et terrae. Et in Iesum Christum, "
            "Filium eius unicum, Dominum nostrum, qui conceptus est de Spiritu Sancto, natus ex "
            "Maria Virgine, passus sub Pontio Pilato, crucifixus, mortuus, et sepultus; descendit "
            "ad inferos; tertia die resurrexit a mortuis; ascendit ad caelos; sedet ad dexteram "
            "Dei Patris omnipotentis; inde venturus est iudicare vivos et mortuos. Credo in "
            "Spiritum Sanctum, sanctam Ecclesiam catholicam, sanctorum communionem, remissionem "
            "peccatorum, carnis resurrectionem, vitam aeternam. Amen."
        ),
    ),
    CatholicPrayer(
        slug="morning-offering",
        title="Morning Offering",
        moment="morning",
        attribution="Traditional Catholic Prayer",
        text=(
            "O Jesus, through the Immaculate Heart of Mary, I offer you my prayers, works, joys, "
            "and sufferings of this day for all the intentions of your Sacred Heart, in union with "
            "the Holy Sacrifice of the Mass throughout the world, for the salvation of souls, the "
            "reparation of sins, the reunion of all Christians, and in particular for the intentions "
            "of the Holy Father this month. Amen."
        ),
    ),
    CatholicPrayer(
        slug="come-holy-spirit",
        title="Come, Holy Spirit",
        moment="morning",
        attribution="Pentecost Sequence / Traditional",
        text=(
            "Come, Holy Spirit, fill the hearts of your faithful and kindle in them the fire of your "
            "love. Send forth your Spirit and they shall be created, and you shall renew the face of "
            "the earth. O God, who by the light of the Holy Spirit did instruct the hearts of the "
            "faithful, grant that by the same Holy Spirit we may be truly wise and ever enjoy his "
            "consolations, through Christ our Lord. Amen."
        ),
    ),
    CatholicPrayer(
        slug="guardian-angel",
        title="Guardian Angel Prayer",
        moment="morning",
        attribution="Traditional Catholic Prayer",
        text=(
            "Angel of God, my guardian dear, to whom God's love commits me here, ever this day be "
            "at my side, to light and guard, to rule and guide. Amen."
        ),
        latin_text=(
            "Angele Dei, qui custos es mei, me tibi commissum pietate superna illumina, custodi, "
            "rege et guberna. Amen."
        ),
    ),
    CatholicPrayer(
        slug="grace-before-meals",
        title="Grace Before Meals",
        moment="morning",
        attribution="Traditional Catholic Prayer",
        text=(
            "Bless us, O Lord, and these thy gifts, which we are about to receive from thy bounty, "
            "through Christ our Lord. Amen."
        ),
        latin_text=(
            "Benedic, Domine, nos et haec tua dona, quae de tua largitate sumus sumpturi. Per "
            "Christum Dominum nostrum. Amen."
        ),
    ),
    CatholicPrayer(
        slug="grace-after-meals",
        title="Grace After Meals",
        moment="evening",
        attribution="Traditional Catholic Prayer",
        text=(
            "We give thee thanks, O almighty God, for all thy benefits, who livest and reignest "
            "forever and ever. Amen."
        ),
        latin_text=(
            "Agimus tibi gratias, omnipotens Deus, pro universis beneficiis tuis: qui vivis et "
            "regnas in saecula saeculorum. Amen."
        ),
    ),
    CatholicPrayer(
        slug="suscipe",
        title="Suscipe (Take, Lord, and Receive)",
        moment="trust",
        attribution="St. Ignatius of Loyola",
        text=(
            "Take, Lord, and receive all my liberty, my memory, my understanding, and my entire will—"
            "all that I have and call my own. You have given all to me. To you, Lord, I return it. "
            "Everything is yours; do with it what you will. Give me only your love and your grace; "
            "that is enough for me. Amen."
        ),
    ),
    CatholicPrayer(
        slug="memorare",
        title="The Memorare",
        moment="trust",
        attribution="Traditional Marian Prayer",
        text=(
            "Remember, O most gracious Virgin Mary, that never was it known that anyone who fled to "
            "your protection, implored your help, or sought your intercession was left unaided. "
            "Inspired by this confidence, I fly unto you, O Virgin of virgins, my Mother. To you do "
            "I come, before you I stand, sinful and sorrowful. O Mother of the Word Incarnate, despise "
            "not my petitions, but in your mercy hear and answer me. Amen."
        ),
        latin_text=(
            "Memorare, o piissima Virgo Maria, a saeculo non esse auditum quemquam ad tua "
            "currentem praesidia, tua implorantem auxilia, tua petentem suffragia esse derelictum. "
            "Ego tali animatus confidentia ad te, Virgo virginum, Mater, curro; ad te venio; "
            "coram te gemens peccator assisto. Noli, Mater Verbi, verba mea despicere, sed audi "
            "propitia et exaudi. Amen."
        ),
    ),
    CatholicPrayer(
        slug="salve-regina",
        title="Salve Regina (Hail, Holy Queen)",
        moment="evening",
        attribution="Traditional Marian Antiphon",
        text=(
            "Hail, holy Queen, Mother of mercy, our life, our sweetness, and our hope. To thee do we "
            "cry, poor banished children of Eve. To thee do we send up our sighs, mourning and "
            "weeping in this valley of tears. Turn then, most gracious advocate, thine eyes of mercy "
            "toward us, and after this our exile, show unto us the blessed fruit of thy womb, Jesus. "
            "O clement, O loving, O sweet Virgin Mary. Amen."
        ),
        latin_text=(
            "Salve, Regina, mater misericordiae: vita, dulcedo, et spes nostra, salve. Ad te "
            "clamamus, exsules filii Hevae. Ad te suspiramus, gementes et flentes in hac lacrimarum "
            "valle. Eia ergo, advocata nostra, illos tuos misericordes oculos ad nos converte. Et "
            "Iesum, benedictum fructum ventris tui, post hoc exsilium ostende. O clemens, o pia, o "
            "dulcis Virgo Maria. Amen."
        ),
    ),
    CatholicPrayer(
        slug="st-michael",
        title="Saint Michael the Archangel",
        moment="trust",
        attribution="Traditional Catholic Prayer",
        text=(
            "Saint Michael the Archangel, defend us in battle. Be our protection against the "
            "wickedness and snares of the devil. May God rebuke him, we humbly pray; and do thou, "
            "O Prince of the heavenly host, by the power of God, cast into hell Satan and all the "
            "evil spirits who prowl about the world seeking the ruin of souls. Amen."
        ),
        latin_text=(
            "Sancte Michael Archangele, defende nos in proelio, contra nequitiam et insidias "
            "diaboli esto praesidium. Imperet illi Deus, supplices deprecamur: tuque, Princeps "
            "militiae caelestis, Satanam aliosque spiritus malignos, qui ad perditionem animarum "
            "pervagantur in mundo, divina virtute in infernum detrude. Amen."
        ),
    ),
    CatholicPrayer(
        slug="anima-christi",
        title="Anima Christi (Soul of Christ)",
        moment="eucharist",
        attribution="14th-Century Eucharistic Prayer",
        text=(
            "Soul of Christ, sanctify me. Body of Christ, save me. Blood of Christ, inebriate me. "
            "Water from the side of Christ, wash me. Passion of Christ, strengthen me. O good Jesus, "
            "hear me. Within your wounds hide me. Permit me not to be separated from you. From the "
            "wicked foe defend me. At the hour of my death call me, and bid me come to you, that with "
            "your saints I may praise you forever and ever. Amen."
        ),
        latin_text=(
            "Anima Christi, sanctifica me. Corpus Christi, salva me. Sanguis Christi, inebria me. "
            "Aqua lateris Christi, lava me. Passio Christi, conforta me. O bone Iesu, exaudi me. "
            "Intra tua vulnera absconde me. Ne permittas me separari a te. Ab hoste maligno "
            "defende me. In hora mortis meae voca me, et iube me venire ad te, ut cum sanctis tuis "
            "laudem te in saecula saeculorum. Amen."
        ),
    ),
    CatholicPrayer(
        slug="act-of-contrition",
        title="Act of Contrition",
        moment="confession",
        attribution="Rite of Penance",
        text=(
            "My God, I am sorry for my sins with all my heart. In choosing to do wrong and failing "
            "to do good, I have sinned against you whom I should love above all things. I firmly intend, "
            "with your help, to do penance, to sin no more, and to avoid whatever leads me to sin. "
            "Our Savior Jesus Christ suffered and died for us. In his name, my God, have mercy. Amen."
        ),
    ),
    CatholicPrayer(
        slug="st-teresa-bookmark",
        title="Let Nothing Disturb You",
        moment="trust",
        attribution="St. Teresa of Avila",
        text=(
            "Let nothing disturb you, let nothing frighten you. All things are passing away; God "
            "never changes. Patience obtains all things. Whoever has God lacks nothing; God alone "
            "suffices. Amen."
        ),
    ),
    CatholicPrayer(
        slug="compline-night",
        title="Night Prayer (Compline Antiphon)",
        moment="evening",
        attribution="Liturgy of the Hours — Night Prayer",
        text=(
            "Protect us, Lord, as we stay awake; watch over us as we sleep, that awake, we may keep "
            "watch with Christ, and asleep, rest in his peace. May the all-powerful Lord grant us a "
            "restful night and a peaceful death. Amen."
        ),
    ),
]


def list_prayers(moment: str | None = None) -> list[CatholicPrayer]:
    """Return all prayers or filter by moment/keyword (core, morning, evening, confession, trust, eucharist)."""
    if not moment or not moment.strip():
        return list(PRAYER_TREASURY)
    needle = moment.strip().lower()
    matched = [
        p
        for p in PRAYER_TREASURY
        if needle in p.moment.lower() or needle in p.title.lower() or needle in p.slug.lower()
    ]
    return matched or list(PRAYER_TREASURY)
