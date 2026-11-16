"""The bill of materials.

The regression that created this module: `wc-column`'s two doors both use `hinge-clip-110`, but one
lands on a side panel (full overlay) and the other on the shared centre gable (half overlay). The
drilling is identical, so nothing in the holes can separate them — only `variant:` can. Collapsing
them into "10 hinges" buys three that will not let the door shut.
"""
from __future__ import annotations

import pytest
from conftest import mk_cabinet, mk_hole, mk_panel

from meble.hardware import Line, bill_of_materials, collared_pins, fitting_quantity
from meble.model import cabinets_for_scope


def bom(proj, cab):
    return {(l.hardware, l.variant): l.quantity for l in bill_of_materials(proj, [cab])}


def hinge(fid, variant, side="side-l", at=(100, 200)):
    return {"id": fid, "hardware": "hinge-clip-110", "variant": variant, "drilling": "manual",
            "door": "door", "side": side, "at": list(at)}


# ------------------------------------------------------------------ quantity

def test_quantity_defaults_to_the_number_of_positions():
    assert fitting_quantity({"at": [50, 200, 350]}) == 3


def test_explicit_quantity_wins_over_the_positions():
    """A shelf-pin fitting's `at` is a list of shelf HEIGHTS; each shelf takes 4 pins."""
    assert fitting_quantity({"at": [1630, 2068], "quantity": 16}) == 16


def test_a_fitting_with_no_positions_still_counts_when_it_says_how_many():
    """Drawer slides have no holes at all — they are mounted on site — but still get bought."""
    assert fitting_quantity({"quantity": 2}) == 2


def test_a_fitting_with_neither_counts_zero_here_and_is_caught_by_validate():
    assert fitting_quantity({"id": "x"}) == 0


# ------------------------------------------------------------------ grouping

def test_same_hardware_different_variant_stays_two_lines(proj):
    """THE regression. One `hardware:` id, two things to buy."""
    cab = mk_cabinet([mk_panel(id="door"), mk_panel(id="side-l"), mk_panel(id="gable")],
                     fittings=[hinge("hg-l", "full", side="side-l"),
                               hinge("hg-r", "half", side="gable")])
    assert bom(proj, cab) == {("hinge-clip-110", "full"): 2, ("hinge-clip-110", "half"): 2}


def test_same_hardware_same_variant_is_summed(proj):
    cab = mk_cabinet([mk_panel(id="door"), mk_panel(id="side-l")],
                     fittings=[hinge("hg-l", "full"), hinge("hg-r", "full")])
    assert bom(proj, cab) == {("hinge-clip-110", "full"): 4}


def test_variantless_hardware_groups_under_a_single_line(proj):
    cab = mk_cabinet([mk_panel(id="a"), mk_panel(id="b")], fittings=[
        {"id": "cf1", "hardware": "confirmat-7x50", "through": "a", "into": "b", "at": [50, 200]},
        {"id": "cf2", "hardware": "confirmat-7x50", "through": "a", "into": "b", "at": [50]},
    ])
    assert bom(proj, cab) == {("confirmat-7x50", None): 3}


def test_unknown_hardware_is_skipped_not_crashed(proj):
    """validate.py reports the broken ref; the buy list must not blow up on it."""
    cab = mk_cabinet([mk_panel(id="a")],
                     fittings=[{"id": "x", "hardware": "no-such", "at": [1]}])
    assert bom(proj, cab) == {}


def test_lines_carry_the_per_cabinet_split(proj):
    cabs = cabinets_for_scope(proj, apartment="bohaterow")
    for line in bill_of_materials(proj, cabs):
        assert sum(line.per_cabinet.values()) == line.quantity, line.label
        assert line.per_cabinet, line.label


def test_readymade_cabinets_contribute_nothing(proj):
    from meble.model import Cabinet
    assert bill_of_materials(proj, [Cabinet(id="ikea", kind="readymade")]) == []


def test_sold_as_comes_from_the_library(proj):
    cab = mk_cabinet([mk_panel(id="d1-bottom")], fittings=[
        {"id": "sl", "hardware": "slide-bb-350", "drilling": "none", "quantity": 1,
         "drawer": "d1-bottom"}])
    (line,) = bill_of_materials(proj, [cab])
    assert line.sold_as == "pair" and line.quantity == 1


def test_label_is_short_and_variant_name_keeps_the_shop_wording():
    line = Line(hardware="h", variant="half", name="Hinge", variant_name="half overlay (półnakładany)")
    assert line.label == "Hinge — half overlay"
    assert "półnakładany" in line.variant_name


# ------------------------------------------------------------------ collared pins

def test_a_through_bore_needs_two_collared_pins(proj):
    """One bore in a gable serves a shelf on each side, so it takes a pin from each direction."""
    cab = mk_cabinet([mk_panel(id="gable", holes=[
        mk_hole("inner", dia=5, depth="through", x=37, y=100, src="pins")])],
        fittings=[{"id": "pins", "hardware": "shelf-pin-5", "drilling": "manual",
                   "at": [100], "quantity": 4}])
    assert collared_pins(proj, [cab]) == 2


def test_blind_pin_bores_need_no_collar(proj):
    cab = mk_cabinet([mk_panel(id="side", holes=[
        mk_hole("inner", dia=5, depth=13, x=37, y=100, src="pins")])],
        fittings=[{"id": "pins", "hardware": "shelf-pin-5", "drilling": "manual",
                   "at": [100], "quantity": 4}])
    assert collared_pins(proj, [cab]) == 0


def test_a_through_hole_that_is_not_a_pin_is_not_counted(proj):
    """Ø5 through holes also occur as confirmat/other stamps; only pin fittings count."""
    cab = mk_cabinet([mk_panel(id="p", holes=[
        mk_hole("outer", dia=5, depth="through", x=37, y=100, src="cf-x")])],
        fittings=[{"id": "cf-x", "hardware": "confirmat-7x50", "at": [100]}])
    assert collared_pins(proj, [cab]) == 0


# ------------------------------------------------------------------ against the real designs

EXPECTED = {
    ("angle-bracket-40", None): 9,       # entryway: wall anchors (ew-base, ew-upper) + the two open shelves + ew-wardrobe partition
    ("confirmat-7x50", None): 199,
    ("dowel-8x30", None): 4,             # entryway hall: ew-upper aligned on the corner base
    ("hinge-alu-frame", "full"): 12,     # living room: the Topal glass doors (plates only are ours)
    ("hinge-clip-110", "full"): 11,
    ("hinge-clip-110", "half"): 5,      # incl. ew-base: the corner door hangs on the shared gable
    ("hinge-clip-110-bm", "full"): 6,    # living room: the bench doors close soft (BLUMOTION)
    ("hinge-clip-110-bm", "half"): 2,
    ("hinge-clip-95-corner", "inset"): 2,  # bench door hung on the fixed corner strip
    ("hinge-clip-110-free", "full"): 12, # living room: TIP-ON doors need UNSPRUNG hinges
    ("hinge-clip-110-free", "half"): 4,
    ("hinge-clip-110", "inset"): 16,     # entryway: wardrobe doors + the hall inner door (ew-upper)
    ("leveler-glide", None): 6,          # entryway: ew-base stands on glides, no bottom panel
    ("plinth-corner", None): 3,
    ("plinth-leg", None): 30,
    ("rafix-20", None): 144,
    ("shelf-corner-support", None): 4,   # lr-tower hiding-place lid, screwed on site
    ("shelf-pin-5", None): 55,           # entryway hall: 2 shoe shelves × 4 pins in each base cabinet; +16 lr-wc-shelves
    ("slide-bb-350", None): 2,
    ("tip-on", None): 17,
}


def test_the_real_bill_of_materials(proj):
    cabs = cabinets_for_scope(proj, apartment="bohaterow")
    got = {(l.hardware, l.variant): l.quantity for l in bill_of_materials(proj, cabs)}
    assert got == EXPECTED


def test_the_hinge_overlays_are_never_merged(proj):
    """Stated separately from the table above because it is the whole point of the feature."""
    cabs = cabinets_for_scope(proj, apartment="bohaterow")
    hinges = [l for l in bill_of_materials(proj, cabs) if l.hardware == "hinge-clip-110"]
    assert len(hinges) == 3, "the overlays collapsed into fewer lines"
    assert sorted(l.variant for l in hinges) == ["full", "half", "inset"]
    half = next(l for l in hinges if l.variant == "half")
    assert sorted(half.per_cabinet) == ["ew-base", "wc-column"], \
        "only wc-column and ew-base hang a sprung door on a gable shared with the next bay"


def test_the_real_collared_pin_count(proj):
    assert collared_pins(proj, cabinets_for_scope(proj, apartment="bohaterow")) == 16   # + ew-base gable


@pytest.mark.parametrize("cab_id,expected", [
    ("wc-column", 4), ("wm-wardrobe", 1), ("sink-vanity", 0), ("open-900", 0),
])
def test_shelf_pin_totals_are_four_per_shelf(proj, cab_id, expected):
    cab = proj.cabinet(cab_id)
    shelves = sum(q for p, q in proj.expanded_panels(cab) if p.role == "shelf")
    assert shelves == expected
    pins = {l.hardware: l.quantity for l in bill_of_materials(proj, [cab])}.get("shelf-pin-5", 0)
    assert pins == expected * 4


# ------------------------------------------------------------------ sourcing: components -> SKUs

from meble.hardware import (alternatives, components_of, price_checked_dates,  # noqa: E402
                            resolve_sourcing)

HINGE_HW = "hinge-clip-110"


def mk_line(hardware, variant=None, quantity=1, sold_as="piece"):
    return Line(hardware=hardware, variant=variant, quantity=quantity, sold_as=sold_as)


def test_hardware_with_no_components_declared_is_one_part(proj):
    assert [c["id"] for c in components_of(proj.hw("confirmat-7x50"))] == ["item"]


def test_a_hinge_is_two_parts(proj):
    """The arm and the mounting plate. Blum sells them as two article numbers."""
    assert [c["id"] for c in components_of(proj.hw(HINGE_HW))] == ["hinge", "plate"]


def test_each_hinge_variant_resolves_to_its_own_sku_plus_a_shared_plate(proj):
    full, _ = resolve_sourcing(proj, mk_line(HINGE_HW, "full", 7), vendor="centrum.meble.pl")
    half, _ = resolve_sourcing(proj, mk_line(HINGE_HW, "half", 3), vendor="centrum.meble.pl")
    assert [b.sku for b in full] == ["71T3550", "173L8100"]
    assert [b.sku for b in half] == ["71T3650", "173L8100"]
    # the plate fits all three overlays, so it is NOT variant-specific
    assert full[1].sku == half[1].sku


def test_quantity_flows_to_every_component(proj):
    """7 hinges need 7 plates. Forgetting that is the whole reason this exists."""
    buys, _ = resolve_sourcing(proj, mk_line(HINGE_HW, "full", 7), vendor="centrum.meble.pl")
    assert [b.quantity for b in buys] == [7, 7]
    assert buys[0].total == round(5.71 * 7, 2)


def test_a_component_with_no_offering_is_reported_not_silently_dropped(proj):
    """The failure this guards: 10 hinges and no plates hangs zero doors."""
    _, missing = resolve_sourcing(proj, mk_line("rafix-20", quantity=18))
    assert len(missing) == 2, missing        # housing + bolt, neither sourced yet


def test_single_part_hardware_reports_one_gap(proj):
    _, missing = resolve_sourcing(proj, mk_line("confirmat-7x50", quantity=85))
    assert len(missing) == 1


def test_a_bundle_offering_covers_several_components_in_one_line(proj):
    """Some vendors sell "hinge with plate" as one SKU. One purchase, both parts satisfied."""
    hw = proj.hw(HINGE_HW)
    original = hw.raw.get("sourcing")
    hw.raw["sourcing"] = [{"vendor": "bundler", "covers": ["hinge", "plate"], "sku": "SET-1",
                           "name": "hinge with plate", "price": 9.0, "checked": "2026-08-18"}]
    try:
        buys, missing = resolve_sourcing(proj, mk_line(HINGE_HW, "full", 5), vendor="bundler")
        assert len(buys) == 1 and buys[0].sku == "SET-1"
        assert buys[0].bundled_with == ("plate",)
        assert missing == []
    finally:
        hw.raw["sourcing"] = original


def test_vendor_filter_isolates_one_shop(proj):
    """Two shops package differently, so the resolution has to be per vendor."""
    buys, _ = resolve_sourcing(proj, mk_line(HINGE_HW, "full", 1), vendor="nobody-here")
    assert buys == []


def test_alternatives_exclude_what_was_chosen(proj):
    line = mk_line(HINGE_HW, "full", 7)
    chosen = {b.sku for b in resolve_sourcing(proj, line, vendor="centrum.meble.pl")[0]}
    alts = {a["sku"] for a in alternatives(proj, line, vendor="centrum.meble.pl")}
    assert "71B3550" in alts, "the soft-close option should be offered"
    assert not (chosen & alts)


def test_alternatives_do_not_leak_across_variants(proj):
    """A full-overlay hinge is not an alternative to a half-overlay one — it does not fit."""
    alts = alternatives(proj, mk_line(HINGE_HW, "half", 3), vendor="centrum.meble.pl")
    assert "71T3550" not in {a.get("sku") for a in alts}


def test_prices_carry_the_date_they_were_checked(proj):
    """A price with no date is a price nobody can trust later."""
    buys, _ = resolve_sourcing(proj, mk_line(HINGE_HW, "full", 1), vendor="centrum.meble.pl")
    for b in buys:
        if b.price is not None:
            assert b.checked, f"{b.sku} has a price but no `checked:` date"


def test_every_sourced_price_in_the_library_is_dated(proj):
    for hw in proj.hardware.values():
        for s in (hw.raw.get("sourcing") or []):
            if s.get("price") is not None:
                assert s.get("checked"), f"{hw.id}/{s.get('sku')}: priced but not dated"


def test_checked_dates_are_reported_for_the_sheet(proj):
    lines = [mk_line(HINGE_HW, "full", 7)]
    assert price_checked_dates(proj, lines, vendor="centrum.meble.pl") == ["2026-08-18", "2026-11-13"]


def test_stale_prices_are_flagged(proj):
    import datetime as dt
    from meble.hardware_pdf import is_stale
    assert is_stale("2020-01-01", dt.date(2026, 8, 18))
    assert not is_stale("2026-08-18", dt.date(2026, 8, 18))
    assert not is_stale("", dt.date(2026, 8, 18))       # undated: not stale, just unpriced
