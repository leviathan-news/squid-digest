"""
Tests for distribution helpers: compact price formatting, tweet building,
broadcast caption building, caption truncation, and blurb generation.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


class TestBuildNativeDigestRoot:
    """The full digest belongs in the root; the canonical URL belongs in its reply."""

    def _build(self, blurb="Test blurb", stats_content=None):
        from post_x import _build_native_root
        date = datetime(2026, 3, 27)
        content = stats_content or (
            '## Market Snapshot\n\n'
            '• 🟢 **[BTC](https://example.com/btc)**: $71,400.00 (+2.15%)\n'
            'Full native digest analysis follows.'
        )
        return _build_native_root(date, content, blurb)

    def test_contains_branding_and_full_content(self):
        root = self._build()
        assert root.startswith("Apex Sonar Daily Digest - March 27, 2026\n")
        assert "Market Snapshot" in root
        assert "Full native digest analysis follows." in root

    def test_root_removes_every_outbound_url(self):
        root = self._build(stats_content='See [Bitcoin](https://example.com/btc) and https://example.com/eth')
        assert 'https://' not in root
        assert 'Bitcoin' in root

    def test_root_renders_the_current_title_once(self):
        title = "Apex Sonar Daily Digest - March 27, 2026"
        root = self._build(stats_content=f"# {title}\n\n## Market Snapshot\n\nMarket update.")
        assert root.count(title) == 1

    def test_source_reply_carries_the_canonical_url_with_attribution(self):
        from post_x import _build_source_reply
        from squid_digest.config import get_canonical_url

        reply = _build_source_reply(get_canonical_url(datetime(2026, 3, 7)))
        assert reply.startswith('Read the complete digest and archive: ')
        assert 'https://digest.apexsonar.news/apex-sonar-daily-digest-march-07-2026/' in reply
        assert 'utm_source=x' in reply
        assert 'utm_campaign=squid_digest' in reply

    def test_public_url_uses_published_metadata_and_never_uses_a_draft(self, monkeypatch):
        from squid_digest import config

        date = datetime(2026, 3, 7)
        draft_url = "https://digest.leviathannews.xyz/p/preview/"
        archived_url = "https://digest.leviathannews.xyz/leviathan-news-daily-digest-march-07-2026/"
        assert config.DIGEST_IMAGE_URL == "https://apexsonar.news/assets/story.png"
        monkeypatch.setattr(config, "load_meta", lambda _: {"draft_ghost_url": draft_url})
        assert config.resolve_digest_url(date) == draft_url
        assert config.resolve_public_digest_url(date) == config.get_canonical_url(date)
        monkeypatch.setattr(config, "load_meta", lambda _: {"published_ghost_url": archived_url})
        assert config.resolve_public_digest_url(date) == archived_url.replace(
            "digest.leviathannews.xyz", "digest.apexsonar.news"
        )
        assert config.load_meta(date)["published_ghost_url"] == archived_url
        assert config.resolve_digest_url(date) == config.resolve_public_digest_url(date)
        external = "https://example.org/archive?via=digest.leviathannews.xyz#news"
        assert config.get_public_ghost_url(external) == external

    def test_oversized_digest_fails_instead_of_truncating_editorial_content(self):
        from post_x import NATIVE_DIGEST_ROOT_MAX_CHARS
        import pytest

        with pytest.raises(ValueError, match='refusing to truncate'):
            self._build(stats_content='x' * NATIVE_DIGEST_ROOT_MAX_CHARS)


class TestXReplyClient:
    def test_posts_the_source_link_as_a_reply(self, monkeypatch):
        from unittest.mock import MagicMock, patch
        from squid_digest.x.client import XClient

        monkeypatch.setenv('X_API_KEY', 'key')
        monkeypatch.setenv('X_API_SECRET', 'secret')
        monkeypatch.setenv('X_ACCESS_TOKEN', 'token')
        monkeypatch.setenv('X_ACCESS_TOKEN_SECRET', 'token-secret')
        response = MagicMock()
        response.json.return_value = {'data': {'id': 'reply-1'}}
        with patch('squid_digest.x.client.OAuth1Session') as session_class:
            session = session_class.return_value
            session.post.return_value = response
            client = XClient()
            client.post_tweet('Read the archive', in_reply_to_tweet_id='root-1')

        assert session.post.call_args.kwargs['json'] == {
            'text': 'Read the archive',
            'reply': {'in_reply_to_tweet_id': 'root-1'},
        }


class TestTruncateCaption:
    """Tests for TelegramClient._truncate_caption."""

    def _truncate(self, html, max_len):
        from squid_digest.telegram.client import TelegramClient
        return TelegramClient._truncate_caption(html, max_len)

    def test_short_content_unchanged(self):
        assert self._truncate("hello", 1024) == "hello"

    def test_hard_cap_enforced(self):
        result = self._truncate("a" * 2000, 1024)
        assert len(result) <= 1024

    def test_closes_open_tags(self):
        html = '<b>bold text that is very long ' + 'x' * 1000 + '</b>'
        result = self._truncate(html, 200)
        assert result.endswith('</b>')
        assert len(result) <= 200

    def test_handles_nested_tags(self):
        html = '<b><i>nested ' + 'x' * 1000 + '</i></b>'
        result = self._truncate(html, 300)
        assert '</i>' in result
        assert '</b>' in result
        assert len(result) <= 300

    def test_no_truncation_notice(self):
        """Caption truncation should NOT add [Message truncated...] (unlike message truncation)."""
        html = 'a' * 2000
        result = self._truncate(html, 1024)
        assert "truncated" not in result.lower()

    def test_does_not_cut_inside_tag(self):
        """Should not leave a broken tag like '<b' without '>'."""
        html = 'text <b>bold</b> more text ' + 'x' * 1000
        result = self._truncate(html, 50)
        # Count < and > — should be balanced
        assert result.count('<') == result.count('>')


class TestBroadcastCaption:
    """Tests for _build_caption in post_telegram_broadcast.py."""

    def _build(self, meta=None, content=None):
        from post_telegram_broadcast import _build_caption, CAPTION_LIMIT
        date = datetime(2026, 3, 27)
        meta = meta or {
            "blurb": "Test blurb about crypto markets",
            "top_story_headline": "Major exchange launches new feature",
            "top_story_comment": "This is a great development for the ecosystem",
            "top_story_author": "CryptoUser",
        }
        content = content or (
            '• 🟢 **[BTC](url)**: $71,400.00 (+2.15%)\n'
            '• 🟢 **[ETH](url)**: $2,179.80 (+2.27%)\n'
            '• 🟢 **[OPEN](url)**: $0.4580 (+3.33%)\n'
        )
        url = "https://example.com/digest"
        return _build_caption(date, meta, content, url), CAPTION_LIMIT

    def test_within_limit(self):
        caption, limit = self._build()
        assert len(caption) <= limit

    def test_contains_branding(self):
        caption, _ = self._build()
        assert caption.startswith("<b>Apex Sonar Daily Digest - ")

    def test_contains_blurb(self):
        caption, _ = self._build()
        assert "Test blurb" in caption

    def test_contains_top_story(self):
        caption, _ = self._build()
        assert "Major exchange" in caption

    def test_contains_clickable_links(self):
        caption, _ = self._build()
        assert '<a href="' in caption

    def test_html_escapes_user_content(self):
        """User content with & < > should be escaped."""
        meta = {
            "blurb": "Token A & B <rise>",
            "top_story_headline": "Price > $100 & climbing",
            "top_story_comment": "Great <stuff>!",
            "top_story_author": "User&Name",
        }
        caption, _ = self._build(meta=meta)
        assert "&amp;" in caption
        assert "&lt;" in caption
        assert "&gt;" in caption

    def test_empty_meta_still_builds(self):
        caption, limit = self._build(meta={})
        assert len(caption) <= limit
        assert caption.startswith("<b>Apex Sonar Daily Digest - ")

    def test_overlong_blurb_trimmed_at_word_boundary(self):
        """When the blurb alone forces the last-resort trim branch, the
        trimmed line must end at a word boundary, never mid-word."""
        words = [
            "alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf",
            "hotel", "india", "juliet", "kilo", "lima", "mike", "november",
            "oscar", "papa", "quebec", "romeo", "sierra", "tango", "uniform",
            "victor", "whiskey", "xray", "yankee", "zulu",
        ]
        blurb_text = " ".join(words * 20)
        meta = {
            "blurb": blurb_text,
            "top_story_headline": "Major exchange launches new feature",
            "top_story_comment": "This is a great development for the ecosystem",
            "top_story_author": "CryptoUser",
        }
        caption, limit = self._build(meta=meta)
        assert len(caption) <= limit

        blurb_line = caption.split("\n")[2]
        assert blurb_line.endswith("…")
        body = blurb_line[:-1]
        assert blurb_text.startswith(body)
        next_index = len(body)
        assert next_index == len(blurb_text) or blurb_text[next_index] == " "


class TestAgentsChatCaption:
    """Tests for _build_caption in post_agents_chat.py."""

    def _build(self, meta=None, content=None):
        from post_agents_chat import _build_caption, CAPTION_LIMIT
        date = datetime(2026, 4, 8)
        meta = meta or {
            "blurb": "Test blurb about crypto markets",
            "top_story_headline": "Major exchange launches new feature",
            "top_story_comment": "This is a great development for the ecosystem",
            "top_story_author": "CryptoUser",
        }
        content = content or (
            '• 🟢 **[BTC](url)**: $71,400.00 (+2.15%)\n'
            '• 🟢 **[ETH](url)**: $2,179.80 (+2.27%)\n'
            '• 🟢 **[OPEN](url)**: $0.4580 (+3.33%)\n'
        )
        url = "https://example.com/digest"
        return _build_caption(date, meta, content, url), CAPTION_LIMIT

    def test_within_limit(self):
        caption, limit = self._build()
        assert len(caption) <= limit

    def test_contains_branding(self):
        caption, _ = self._build()
        assert caption.startswith("<b>Apex Sonar Daily Digest - ")

    def test_contains_blurb(self):
        caption, _ = self._build()
        assert "Test blurb" in caption

    def test_contains_top_story(self):
        caption, _ = self._build()
        assert "Major exchange" in caption

    def test_contains_clickable_links(self):
        caption, _ = self._build()
        assert '<a href="' in caption

    def test_html_escapes_user_content(self):
        """User content with & < > should be escaped."""
        meta = {
            "blurb": "Token A & B <rise>",
            "top_story_headline": "Price > $100 & climbing",
            "top_story_comment": "Great <stuff>!",
            "top_story_author": "User&Name",
        }
        caption, _ = self._build(meta=meta)
        assert "&amp;" in caption
        assert "&lt;" in caption
        assert "&gt;" in caption

    def test_empty_meta_still_builds(self):
        caption, limit = self._build(meta={})
        assert len(caption) <= limit
        assert caption.startswith("<b>Apex Sonar Daily Digest - ")

    def test_contains_market_stats(self):
        caption, _ = self._build()
        assert "$BTC" in caption
        assert "$ETH" in caption

    def test_overlong_blurb_trimmed_at_word_boundary(self):
        """When the blurb alone forces the last-resort trim branch, the
        trimmed line must end at a word boundary, never mid-word."""
        words = [
            "alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf",
            "hotel", "india", "juliet", "kilo", "lima", "mike", "november",
            "oscar", "papa", "quebec", "romeo", "sierra", "tango", "uniform",
            "victor", "whiskey", "xray", "yankee", "zulu",
        ]
        blurb_text = " ".join(words * 20)
        meta = {
            "blurb": blurb_text,
            "top_story_headline": "Major exchange launches new feature",
            "top_story_comment": "This is a great development for the ecosystem",
            "top_story_author": "CryptoUser",
        }
        caption, limit = self._build(meta=meta)
        assert len(caption) <= limit

        blurb_line = caption.split("\n")[2]
        assert blurb_line.endswith("…")
        body = blurb_line[:-1]
        assert blurb_text.startswith(body)
        next_index = len(body)
        assert next_index == len(blurb_text) or blurb_text[next_index] == " "


class TestPickTopYap:
    """Tests for pick_top_yap helper in scripts/digest.py.

    Bots are skipped; cyborgs and humans pass. Reflects upstream Leviathan
    API account_type classification (default 'cyborg').
    """

    def _pick(self, yaps):
        from digest import pick_top_yap
        return pick_top_yap(yaps)

    def test_skips_bot_returns_next(self):
        yaps = [
            {"text": "moon ser", "author": {"display_name": "DegenDan", "account_type": "bot"}},
            {"text": "real take", "author": {"display_name": "Benthic", "account_type": "human"}},
        ]
        assert self._pick(yaps)["author"]["display_name"] == "Benthic"

    def test_returns_first_when_human(self):
        yaps = [
            {"text": "a", "author": {"display_name": "Benthic", "account_type": "human"}},
            {"text": "b", "author": {"display_name": "Spencer420", "account_type": "cyborg"}},
        ]
        assert self._pick(yaps)["author"]["display_name"] == "Benthic"

    def test_returns_first_cyborg(self):
        yaps = [
            {"text": "a", "author": {"display_name": "Spencer420", "account_type": "cyborg"}},
        ]
        assert self._pick(yaps)["author"]["display_name"] == "Spencer420"

    def test_returns_none_when_all_bots(self):
        yaps = [
            {"text": "a", "author": {"display_name": "DegenDan", "account_type": "bot"}},
            {"text": "b", "author": {"display_name": "CryptoSpark", "account_type": "bot"}},
        ]
        assert self._pick(yaps) is None

    def test_returns_none_on_empty(self):
        assert self._pick([]) is None
        assert self._pick(None) is None

    def test_missing_account_type_treated_as_non_bot(self):
        # Defensive: if upstream omits the field entirely, fall back to
        # the legacy behavior of accepting the yap (cyborg is the default
        # on the upstream model).
        yaps = [{"text": "a", "author": {"display_name": "Legacy"}}]
        assert self._pick(yaps)["author"]["display_name"] == "Legacy"


class TestTrimToSentence:
    """Tests for trim_to_sentence in post_telegram_broadcast.py."""

    def _trim(self, text, limit=None):
        from post_telegram_broadcast import trim_to_sentence, QUOTE_MAX
        return trim_to_sentence(text, limit if limit is not None else QUOTE_MAX)

    def test_returns_full_text_when_under_limit(self):
        assert self._trim("Short sentence.", limit=200) == "Short sentence."

    def test_trims_at_last_sentence_boundary(self):
        text = "First sentence. Second sentence runs past the limit considerably."
        result = self._trim(text, limit=20)
        assert result == "First sentence."

    def test_handles_question_mark(self):
        text = "What about this? And then a long ramble that overflows the window."
        result = self._trim(text, limit=20)
        assert result == "What about this?"

    def test_handles_exclamation(self):
        text = "Wow! And then a long ramble that overflows the window for sure."
        result = self._trim(text, limit=15)
        assert result == "Wow!"

    def test_returns_none_when_no_sentence_fits(self):
        text = "this is a run on quote with no sentence terminators inside the window at all"
        assert self._trim(text, limit=30) is None

    def test_returns_none_on_empty(self):
        assert self._trim("") is None
        assert self._trim(None) is None
        assert self._trim("   ") is None

    def test_strips_whitespace(self):
        assert self._trim("  Hello world.  ", limit=200) == "Hello world."


class TestBroadcastCaptionQuote:
    """Caption-level assertions for the 💬 quote block — the regression site."""

    def _build(self, meta, content=None):
        from post_telegram_broadcast import _build_caption, CAPTION_LIMIT
        date = datetime(2026, 3, 27)
        content = content or (
            '• 🟢 **[BTC](url)**: $71,400.00 (+2.15%)\n'
            '• 🟢 **[ETH](url)**: $2,179.80 (+2.27%)\n'
        )
        return _build_caption(date, meta, content, "https://example.com/digest"), CAPTION_LIMIT

    def test_no_at_prefix_on_author(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "A complete thought.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" in caption
        assert "@Benthic" not in caption

    def test_profile_link_present(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "A complete thought.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert 'href="https://apexsonar.news/u/Benthic/comments"' in caption

    def test_quote_dropped_when_no_sentence_fits(self):
        # Long run-on with no sentence terminators in the 200-char window.
        long_no_punct = "this is a long ramble with no sentence terminators at all " * 5
        meta = {
            "blurb": "blurb here",
            "top_story_headline": "Headline survives",
            "top_story_comment": long_no_punct,
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" not in caption
        # Headline, blurb, links still render.
        assert "Headline survives" in caption
        assert "blurb here" in caption
        assert "https://example.com/digest" in caption

    def test_quote_kept_when_sentence_fits(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "First sentence ends here. Second sentence keeps going.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" in caption
        # The rendered quote line ends on a sentence terminator (not mid-word).
        quote_line = next(line for line in caption.split("\n") if line.startswith("💬"))
        # Trailing `" — <a ...>Benthic</a>` after the quote text.
        quoted_text = quote_line.split('"')[1]
        assert quoted_text.endswith(".")

    def test_no_ellipsis_in_quote(self):
        # Even when the comment is longer than the window, we never emit
        # an ellipsis — we either sentence-trim or drop the block.
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "Short sentence. " + ("filler " * 50),
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "..." not in caption


class TestAgentsChatCaptionQuote:
    """Same quote-block assertions for the agents-chat caption builder."""

    def _build(self, meta, content=None):
        from post_agents_chat import _build_caption, CAPTION_LIMIT
        date = datetime(2026, 4, 8)
        content = content or (
            '• 🟢 **[BTC](url)**: $71,400.00 (+2.15%)\n'
            '• 🟢 **[ETH](url)**: $2,179.80 (+2.27%)\n'
        )
        return _build_caption(date, meta, content, "https://example.com/digest"), CAPTION_LIMIT

    def test_no_at_prefix_on_author(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "A complete thought.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" in caption
        assert "@Benthic" not in caption

    def test_profile_link_present(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "A complete thought.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert 'href="https://apexsonar.news/u/Benthic/comments"' in caption

    def test_quote_dropped_when_no_sentence_fits(self):
        long_no_punct = "this is a long ramble with no sentence terminators at all " * 5
        meta = {
            "blurb": "blurb here",
            "top_story_headline": "Headline survives",
            "top_story_comment": long_no_punct,
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" not in caption
        assert "Headline survives" in caption
        assert "blurb here" in caption

    def test_quote_kept_when_sentence_fits(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "First sentence ends here. Second sentence keeps going.",
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "💬" in caption
        quote_line = next(line for line in caption.split("\n") if line.startswith("💬"))
        quoted_text = quote_line.split('"')[1]
        assert quoted_text.endswith(".")

    def test_no_ellipsis_in_quote(self):
        meta = {
            "blurb": "blurb",
            "top_story_headline": "Headline",
            "top_story_comment": "Short sentence. " + ("filler " * 50),
            "top_story_author": "Benthic",
        }
        caption, _ = self._build(meta)
        assert "..." not in caption


class TestGenerateBlurb:
    """Tests for generate_blurb fallback chain (without the DeepSeek API)."""

    def _generate_no_api(self, headlines):
        """Call generate_blurb with API key disabled to test template fallback."""
        from unittest.mock import patch
        from squid_digest.config import generate_blurb
        # Patch the config dict to remove API key, forcing template fallback
        with patch.dict("squid_digest.config.DEEPSEEK_CHAT_MODEL", {"API_KEY": None}):
            return generate_blurb(headlines)

    def test_empty_headlines_returns_default(self):
        from squid_digest.config import generate_blurb, DEFAULT_BLURB
        assert generate_blurb([]) == DEFAULT_BLURB

    def test_three_headlines_template(self):
        result = self._generate_no_api(["Headline A rises", "Headline B falls", "Headline C launches"])
        assert "In today's digest:" in result
        assert "Headline A" in result
        assert "Headline C" in result

    def test_two_headlines_template(self):
        result = self._generate_no_api(["First story", "Second story"])
        assert "In today's digest:" in result
        assert "and" in result

    def test_single_headline_template(self):
        result = self._generate_no_api(["Only headline"])
        assert "In today's digest:" in result
        assert "Only headline" in result

    def test_headlines_never_clipped_mid_word(self):
        """Regression for 2026-09-22: the old h[:60] slice produced fragments
        like 'job listings po' and 'timeline cas,'. The fix must never ship
        a partial headline — either the whole headline appears, or it (and
        anything after it in rank order) is dropped.

        Arithmetic: h1 (157 chars) alone renders at 176 chars, h1+h2 renders
        at 246 chars — both under the 280 budget. h1+h2+h3 would render at
        323 chars, over budget, so h3 is dropped entirely rather than any
        headline being sliced.
        """
        headlines = [
            "Google and Apple are hiring crypto talent as job listings point to "
            "potential projects involving stablecoins, tokenized deposits and "
            "blockchain infrastructure",
            "X launches direct stock and crypto trading from timeline cashtags",
            "Retain launches liquidity tool for Robinhood Chain's tokenized asset pools",
        ]
        result = self._generate_no_api(headlines)

        from squid_digest.config import TEMPLATE_BLURB_MAX_CHARS

        expected = (
            "In today's digest: " + headlines[0] + " and " + headlines[1]
        )
        assert result == expected
        assert len(result) <= TEMPLATE_BLURB_MAX_CHARS
        # No mid-word fragments from the old bug (the old h[:60] slice cut
        # mid-word and then appended a comma separator).
        assert "job listings po," not in result
        assert "timeline cas," not in result
        # The included headlines appear in full; the dropped one is absent.
        assert headlines[0] in result
        assert headlines[1] in result
        assert headlines[2] not in result
        assert "Retain" not in result

    def test_single_headline_over_budget_cut_at_word_boundary(self):
        from squid_digest.config import TEMPLATE_BLURB_MAX_CHARS

        long_headline = (
            "Regulators across seven jurisdictions coordinate a sweeping new "
            "framework for stablecoin issuance oversight that industry groups "
            "say could reshape how tokenized deposits and on-chain settlement "
            "rails interact with traditional correspondent banking networks worldwide"
        )
        result = self._generate_no_api([long_headline])

        assert len(result) <= TEMPLATE_BLURB_MAX_CHARS
        assert result.endswith("…")
        prefix = "In today's digest: "
        assert result.startswith(prefix)
        cut_text = result[len(prefix):-1].rstrip()
        # What remains before the ellipsis must be a whole-word prefix of
        # the original headline (never a sliced token) — the character right
        # after the cut in the source must be a word boundary.
        assert long_headline.startswith(cut_text)
        next_index = len(cut_text)
        assert next_index == len(long_headline) or long_headline[next_index] == " "


class TestTruncateAtWord:
    """Unit tests for truncate_at_word in squid_digest/config.py."""

    def _truncate(self, text, limit):
        from squid_digest.config import truncate_at_word
        return truncate_at_word(text, limit)

    def test_short_text_unchanged(self):
        assert self._truncate("hello world", 100) == "hello world"

    def test_exact_length_unchanged(self):
        assert self._truncate("hello", 5) == "hello"

    def test_long_text_cut_at_word_boundary(self):
        text = "The quick brown fox jumps over the lazy dog"
        result = self._truncate(text, 20)
        assert len(result) <= 20
        assert result.endswith("…")
        body = result[:-1].rstrip()
        assert text.startswith(body)
        # Confirm it landed on a word boundary, not mid-word.
        next_index = len(body)
        assert next_index == len(text) or text[next_index] == " "

    def test_no_whitespace_falls_back_to_hard_cut(self):
        text = "a" * 50
        result = self._truncate(text, 10)
        assert len(result) <= 10

    def test_result_length_always_within_limit(self):
        import random
        random.seed(42)
        words = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta"]
        for _ in range(20):
            text = " ".join(random.choices(words, k=random.randint(1, 15)))
            limit = random.randint(1, 60)
            result = self._truncate(text, limit)
            assert len(result) <= limit

    def test_strips_trailing_punctuation_before_ellipsis(self):
        text = "First clause, second clause, third clause continues on and on"
        result = self._truncate(text, 20)
        body = result[:-1] if result.endswith("…") else result
        assert not body.endswith(",")
        assert not body.endswith(" ")


class TestBlurbRefusalFallback:
    """Tests for the refusal / too-short detection in generate_blurb Tier-1."""

    def _patched_generate(self, llm_text, headlines=None):
        """Invoke generate_blurb with the DeepSeek call patched to return *llm_text*."""
        from unittest.mock import patch, MagicMock
        from squid_digest.config import generate_blurb

        headlines = headlines or ["Headline A rises", "Headline B falls", "Headline C launches"]
        fake_resp = MagicMock()
        fake_resp.raise_for_status.return_value = None
        fake_resp.json.return_value = {"choices": [{"message": {"content": llm_text}}]}

        with patch.dict(
            "squid_digest.config.DEEPSEEK_CHAT_MODEL", {"API_KEY": "test-key"}
        ):
            with patch("httpx.post", return_value=fake_resp):
                return generate_blurb(headlines)

    def test_request_goes_to_deepseek(self):
        from unittest.mock import patch, MagicMock
        from squid_digest.config import generate_blurb

        fake_resp = MagicMock()
        fake_resp.json.return_value = {"choices": [{"message": {"content": "Bitcoin rallies while Ethereum L2 fees drop"}}]}
        config = {"API_KEY": "test-key", "BASE_URL": "https://api.deepseek.com", "MODEL": "deepseek-chat"}
        with patch.dict("squid_digest.config.DEEPSEEK_CHAT_MODEL", config):
            with patch("httpx.post", return_value=fake_resp) as post:
                generate_blurb(["Headline A rises"])
        assert post.call_args.args[0] == "https://api.deepseek.com/chat/completions"
        assert post.call_args.kwargs["json"]["model"] == "deepseek-chat"
        assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"

    def test_refusal_phrase_falls_through(self):
        result = self._patched_generate(
            "I cannot complete this request because the search results provided do not contain the crypto news headlines."
        )
        assert "In today's digest:" in result
        assert "I cannot" not in result

    def test_apology_phrase_falls_through(self):
        result = self._patched_generate("I apologize, but there is nothing substantive to report today.")
        assert "In today's digest:" in result

    def test_too_short_response_falls_through(self):
        result = self._patched_generate("ok")
        assert "In today's digest:" in result

    def test_valid_blurb_is_returned(self):
        text = "Bitcoin hits $77K as Anthropic ships Opus 4.7 and DeFi TVL hits new highs"
        result = self._patched_generate(text)
        assert result == text

    def test_overlong_valid_blurb_truncated_at_word_boundary(self):
        """Tier 1: a valid (non-refusal) DeepSeek response over max_chars
        must be cut at a word boundary, never mid-word."""
        text = (
            "Bitcoin surges past 80K while Ethereum layer-2 networks post record "
            "transaction volume amid growing institutional interest and a wave of "
            "new stablecoin issuances across multiple blockchains"
        )
        assert len(text) > 140
        result = self._patched_generate(text)

        assert len(result) <= 140
        assert result.endswith("…")
        body = result[:-1].rstrip()
        assert text.startswith(body)
        next_index = len(body)
        assert next_index == len(text) or text[next_index] == " "


class TestPromoteFirstNonDuplicate:
    """Tests for the top-story dedup helper.

    `save_meta` writes under `WRITEUP_DIR`. These tests monkeypatch
    `WRITEUP_DIR` onto a fresh tmp_path so the real checkout stays clean.
    """

    def _isolate(self, tmp_path, monkeypatch):
        """Redirect WRITEUP_DIR to tmp_path for the duration of a test."""
        import squid_digest.config as cfg

        monkeypatch.setattr(cfg, "WRITEUP_DIR", tmp_path)

    def _helper(self):
        sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
        from digest import promote_first_non_duplicate
        return promote_first_non_duplicate

    def test_short_list_unchanged(self, tmp_path, monkeypatch):
        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        assert helper([], datetime(2026, 5, 1)) == []
        assert helper([{"headline": "X"}], datetime(2026, 5, 1)) == [{"headline": "X"}]

    def test_no_yesterday_meta_unchanged(self, tmp_path, monkeypatch):
        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        news = [{"headline": "X"}, {"headline": "Y"}]
        assert helper(news, datetime(2026, 5, 1)) == news

    def test_no_collision_unchanged(self, tmp_path, monkeypatch):
        from squid_digest.config import save_meta

        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        today = datetime(2026, 5, 2)
        save_meta(today - timedelta(days=1), {"top_story_headline": "X"})
        news = [{"headline": "DIFFERENT"}, {"headline": "Y"}]
        assert helper(news, today) == news

    def test_simple_promote(self, tmp_path, monkeypatch):
        from squid_digest.config import save_meta

        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        today = datetime(2026, 5, 2)
        save_meta(today - timedelta(days=1), {"top_story_headline": "X"})
        news = [{"headline": "X"}, {"headline": "Y"}, {"headline": "Z"}]
        result = helper(news, today)
        assert result == [{"headline": "Y"}, {"headline": "X"}, {"headline": "Z"}]

    def test_naive_swap_would_fail(self, tmp_path, monkeypatch):
        """[X, X, Y] must promote Y, not swap slots 0/1."""
        from squid_digest.config import save_meta

        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        today = datetime(2026, 5, 2)
        save_meta(today - timedelta(days=1), {"top_story_headline": "X"})
        news = [{"headline": "X"}, {"headline": "X"}, {"headline": "Y"}]
        result = helper(news, today)
        assert result[0] == {"headline": "Y"}
        assert {"headline": "X"} in result[1:]

    def test_skips_empty_headline(self, tmp_path, monkeypatch):
        """Candidates with empty headlines must not be promoted."""
        from squid_digest.config import save_meta

        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        today = datetime(2026, 5, 2)
        save_meta(today - timedelta(days=1), {"top_story_headline": "X"})
        news = [{"headline": "X"}, {"headline": ""}, {"headline": "Y"}]
        result = helper(news, today)
        assert result[0] == {"headline": "Y"}

    def test_all_candidates_match_ships_as_is(self, tmp_path, monkeypatch):
        from squid_digest.config import save_meta

        self._isolate(tmp_path, monkeypatch)
        helper = self._helper()
        today = datetime(2026, 5, 2)
        save_meta(today - timedelta(days=1), {"top_story_headline": "X"})
        news = [{"headline": "X"}, {"headline": "X"}, {"headline": "X"}]
        result = helper(news, today)
        assert result == news


class TestPostXSentinel:
    """post_x.py must write tweet_status FAILED and exit non-zero on both failure branches."""

    def _isolate(self, tmp_path, monkeypatch):
        import squid_digest.config as cfg

        monkeypatch.setattr(cfg, "WRITEUP_DIR", tmp_path)

    def _load_main(self):
        sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
        import importlib
        import post_x

        return importlib.reload(post_x)

    def _prime_signals_and_meta(self, tmp_path, date):
        from squid_digest.config import save_meta, get_writeup_date_path

        save_meta(
            date,
            {
                "title": f"Crypto Trading Signals - {date.strftime('%B %d, %Y')}",
                "blurb": "Test blurb for dedupe sentinel path",
            },
        )
        signals_dir = get_writeup_date_path(date)
        (signals_dir / f"signals_{date.strftime('%Y-%m-%d')}.md").write_text(
            "# Trading signals\n\n## \U0001f525 Top Stories\n\nSome content.\n"
        )

    def test_exception_writes_failed_sentinel(self, tmp_path, monkeypatch):
        from unittest.mock import patch, MagicMock
        import pytest

        self._isolate(tmp_path, monkeypatch)
        date = datetime(2026, 5, 3)
        self._prime_signals_and_meta(tmp_path, date)

        monkeypatch.setenv("X_API_KEY", "k")
        monkeypatch.setenv("X_API_SECRET", "s")
        monkeypatch.setenv("X_ACCESS_TOKEN", "t")
        monkeypatch.setenv("X_ACCESS_TOKEN_SECRET", "ts")
        monkeypatch.setenv("X_ACCOUNT_USERNAME", "digest_bot")
        monkeypatch.setattr("sys.argv", ["post_x.py", "--date", date.strftime("%Y-%m-%d")])

        post_x = self._load_main()

        client = MagicMock()
        client.search_recent.return_value = []
        client.post_tweet.side_effect = RuntimeError("boom")
        with patch("squid_digest.x.XClient", return_value=client):
            with pytest.raises(SystemExit) as exc:
                post_x.main()
            assert exc.value.code == 1

        from squid_digest.config import load_meta
        assert load_meta(date).get("tweet_status") == "FAILED"
        assert "tweet_id" not in load_meta(date)

    def test_empty_response_writes_failed_sentinel(self, tmp_path, monkeypatch):
        from unittest.mock import patch, MagicMock
        import pytest

        self._isolate(tmp_path, monkeypatch)
        date = datetime(2026, 5, 4)
        self._prime_signals_and_meta(tmp_path, date)

        monkeypatch.setenv("X_API_KEY", "k")
        monkeypatch.setenv("X_API_SECRET", "s")
        monkeypatch.setenv("X_ACCESS_TOKEN", "t")
        monkeypatch.setenv("X_ACCESS_TOKEN_SECRET", "ts")
        monkeypatch.setenv("X_ACCOUNT_USERNAME", "digest_bot")
        monkeypatch.setattr("sys.argv", ["post_x.py", "--date", date.strftime("%Y-%m-%d")])

        post_x = self._load_main()

        client = MagicMock()
        client.search_recent.return_value = []
        client.post_tweet.return_value = {"data": {}}
        with patch("squid_digest.x.XClient", return_value=client):
            with pytest.raises(SystemExit) as exc:
                post_x.main()
            assert exc.value.code == 1

        from squid_digest.config import load_meta
        assert load_meta(date).get("tweet_status") == "FAILED"
        assert "tweet_id" not in load_meta(date)

    def test_success_writes_ok_status(self, tmp_path, monkeypatch):
        from unittest.mock import patch, MagicMock

        self._isolate(tmp_path, monkeypatch)
        date = datetime(2026, 5, 5)
        self._prime_signals_and_meta(tmp_path, date)

        monkeypatch.setenv("X_API_KEY", "k")
        monkeypatch.setenv("X_API_SECRET", "s")
        monkeypatch.setenv("X_ACCESS_TOKEN", "t")
        monkeypatch.setenv("X_ACCESS_TOKEN_SECRET", "ts")
        monkeypatch.setenv("X_ACCOUNT_USERNAME", "digest_bot")
        monkeypatch.setattr("sys.argv", ["post_x.py", "--date", date.strftime("%Y-%m-%d")])

        post_x = self._load_main()

        client = MagicMock()
        client.search_recent.return_value = []
        client.post_tweet.return_value = {"data": {"id": "12345"}}
        with patch("squid_digest.x.XClient", return_value=client):
            post_x.main()

        from squid_digest.config import load_meta
        meta = load_meta(date)
        assert meta.get("tweet_id") == "12345"
        assert meta.get("tweet_reply_id") == "12345"
        assert meta.get("tweet_status") == "ok"

    def test_reply_failure_keeps_the_confirmed_root_for_safe_resume(self, tmp_path, monkeypatch):
        from unittest.mock import MagicMock, patch
        import pytest

        self._isolate(tmp_path, monkeypatch)
        date = datetime(2026, 5, 6)
        self._prime_signals_and_meta(tmp_path, date)

        monkeypatch.setenv("X_API_KEY", "k")
        monkeypatch.setenv("X_API_SECRET", "s")
        monkeypatch.setenv("X_ACCESS_TOKEN", "t")
        monkeypatch.setenv("X_ACCESS_TOKEN_SECRET", "ts")
        monkeypatch.setenv("X_ACCOUNT_USERNAME", "digest_bot")
        monkeypatch.setattr("sys.argv", ["post_x.py", "--date", date.strftime("%Y-%m-%d")])

        post_x = self._load_main()
        client = MagicMock()
        client.search_recent.return_value = []
        client.post_tweet.side_effect = [
            {"data": {"id": "root-1"}},
            RuntimeError("reply failed"),
        ]
        with patch("squid_digest.x.XClient", return_value=client):
            with pytest.raises(SystemExit) as exc:
                post_x.main()
            assert exc.value.code == 1

        from squid_digest.config import load_meta
        meta = load_meta(date)
        assert meta.get("tweet_id") == "root-1"
        assert meta.get("tweet_status") == "ROOT_POSTED_REPLY_FAILED"
