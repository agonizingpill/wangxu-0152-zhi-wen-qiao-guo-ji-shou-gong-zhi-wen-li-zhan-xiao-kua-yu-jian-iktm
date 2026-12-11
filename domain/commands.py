"""业务命令和角色边界。"""
from domain import texture, sheet, term, judgment, edition, trial

OPERATIONS = {
    'register-texture': (texture.register_texture, ('admin',)),
    'texture-record': (texture.texture_record, ('viewer', 'operator', 'admin')),
    'workshop-swatches': (texture.workshop_swatches, ('viewer', 'operator', 'admin')),
    'grammage-range': (texture.grammage_range, ('viewer', 'operator', 'admin')),
    'surface-families': (texture.surface_families, ('viewer', 'operator', 'admin')),
    'touch-grade': (texture.touch_grade, ('viewer', 'operator', 'admin')),
    'withdrawn-textures': (texture.withdrawn_textures, ('operator', 'admin')),
    'lightweight-sample': (texture.lightweight_sample, ('viewer', 'operator', 'admin')),
    'withdraw-texture': (texture.withdraw_texture, ('admin',)),
    'offer-sheet': (sheet.offer_sheet, ('operator', 'admin')),
    'sheet-record': (sheet.sheet_record, ('viewer', 'operator', 'admin')),
    'maker-catalog': (sheet.maker_catalog, ('viewer', 'operator', 'admin')),
    'texture-availability': (sheet.texture_availability, ('viewer', 'operator', 'admin')),
    'region-offer': (sheet.region_offer, ('viewer', 'operator', 'admin')),
    'paper-supply': (sheet.paper_supply, ('viewer', 'operator', 'admin')),
    'withdrawn-sheets': (sheet.withdrawn_sheets, ('operator', 'admin')),
    'weight-stock': (sheet.weight_stock, ('operator', 'admin')),
    'remove-sheet': (sheet.remove_sheet, ('admin',)),
    'reduce-stock': (sheet.reduce_stock, ('operator', 'admin')),
    'submit-translation': (term.submit_translation, ('operator', 'admin')),
    'term-record': (term.term_record, ('viewer', 'operator', 'admin')),
    'sample-vocab': (term.sample_vocab, ('viewer', 'operator', 'admin')),
    'language-variants': (term.language_variants, ('viewer', 'operator', 'admin')),
    'waiting-terms': (term.waiting_terms, ('operator', 'admin')),
    'retracted-terms': (term.retracted_terms, ('admin',)),
    'high-confidence': (term.high_confidence, ('viewer', 'operator', 'admin')),
    'surface-names': (term.surface_names, ('operator', 'admin')),
    'accept-translation': (term.accept_translation, ('admin',)),
    'retract-translation': (term.retract_translation, ('admin',)),
    'label-query': (judgment.label_query, ('operator', 'admin')),
    'judgment-record': (judgment.judgment_record, ('viewer', 'operator', 'admin')),
    'locale-probes': (judgment.locale_probes, ('viewer', 'operator', 'admin')),
    'exact-label': (judgment.exact_label, ('viewer', 'operator', 'admin')),
    'graded-levels': (judgment.graded_levels, ('viewer', 'operator', 'admin')),
    'wrong-texture-labels': (judgment.wrong_texture_labels, ('operator', 'admin')),
    'void-labels': (judgment.void_labels, ('operator', 'admin')),
    'query-coverage': (judgment.query_coverage, ('viewer', 'operator', 'admin')),
    'discard-judgment': (judgment.discard_judgment, ('admin',)),
    'score-locale': (judgment.score_locale, ('operator', 'admin')),
    'publish-locale': (edition.publish_locale, ('admin',)),
    'edition-record': (edition.edition_record, ('viewer', 'operator', 'admin')),
    'release-book': (edition.release_book, ('viewer', 'operator', 'admin')),
    'language-status': (edition.language_status, ('viewer', 'operator', 'admin')),
    'stale-release-book': (edition.stale_release_book, ('operator', 'admin')),
    'high-quality-release': (edition.high_quality_release, ('viewer', 'operator', 'admin')),
    'releases-sample-floor': (edition.releases_sample_floor, ('operator', 'admin')),
    'fair-lookup': (edition.fair_lookup, ('viewer', 'operator', 'admin')),
    'open-sheets': (trial.open_sheets, ('operator', 'admin')),
    'trial-open': (trial.open_sheets, ('operator', 'admin')),
    'trial-sheet': (trial.record_sheet, ('viewer', 'operator', 'admin')),
    'trial-group': (trial.record_group, ('viewer', 'operator', 'admin')),
    'trial-score': (trial.score_group, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def worker_once(conn):
    edition.expire(conn)
