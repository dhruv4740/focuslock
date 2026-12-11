package com.focuslock.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BudgetsTest {

    // ── AppMode.fromWire ─────────────────────────────────────────────────────

    @Test
    fun `known wire values map to their mode`() {
        assertEquals(AppMode.OFF, AppMode.fromWire("off", inTargetApps = true))
        assertEquals(AppMode.FRICTION_ONLY, AppMode.fromWire("friction_only", inTargetApps = true))
        assertEquals(AppMode.LIMIT, AppMode.fromWire("limit", inTargetApps = false))
        assertEquals(AppMode.HARD_BLOCK, AppMode.fromWire("hard_block", inTargetApps = false))
    }

    @Test
    fun `missing mode falls back to LIMIT for a target app and OFF otherwise`() {
        assertEquals(AppMode.LIMIT, AppMode.fromWire(null, inTargetApps = true))
        assertEquals(AppMode.OFF, AppMode.fromWire(null, inTargetApps = false))
    }

    @Test
    fun `unknown mode uses the same fallback as a missing one`() {
        assertEquals(AppMode.LIMIT, AppMode.fromWire("garbage", inTargetApps = true))
        assertEquals(AppMode.OFF, AppMode.fromWire("garbage", inTargetApps = false))
    }

    // ── idFor ────────────────────────────────────────────────────────────────

    @Test
    fun `idFor lowercases and joins words with underscores`() {
        assertEquals("social_media", Budgets.idFor("Social Media"))
        assertEquals("games", Budgets.idFor("  Games!! "))
        assertEquals("news_2", Budgets.idFor("News & 2"))
    }

    @Test
    fun `idFor falls back to category when nothing usable is left`() {
        assertEquals("category", Budgets.idFor(""))
        assertEquals("category", Budgets.idFor("!!!"))
    }

    // ── categoryOf ───────────────────────────────────────────────────────────

    @Test
    fun `categoryOf returns the category listing the package`() {
        val cats = mapOf(
            "games" to AppCategory("Games", setOf("com.game")),
            "social" to AppCategory("Social", setOf("com.insta"))
        )
        val hit = Budgets.categoryOf("com.insta", cats)
        assertEquals("social", hit?.first)
        assertEquals("Social", hit?.second?.name)
    }

    @Test
    fun `categoryOf returns null for an uncategorised package`() {
        val cats = mapOf("games" to AppCategory("Games", setOf("com.game")))
        assertNull(Budgets.categoryOf("com.other", cats))
        assertNull(Budgets.categoryOf("com.game", emptyMap()))
    }

    @Test
    fun `categoryOf picks the lowest id when a package is in two categories`() {
        val cats = mapOf(
            "zeta" to AppCategory("Zeta", setOf("com.both")),
            "alpha" to AppCategory("Alpha", setOf("com.both"))
        )
        assertEquals("alpha", Budgets.categoryOf("com.both", cats)?.first)
    }

    // ── categories wire format ───────────────────────────────────────────────

    @Test
    fun `categoriesFromWire returns empty for a missing or malformed field`() {
        assertTrue(Budgets.categoriesFromWire(null).isEmpty())
        assertTrue(Budgets.categoriesFromWire("not a map").isEmpty())
    }

    @Test
    fun `categoriesFromWire reads Firestore longs and skips bad entries`() {
        val raw = mapOf<Any, Any>(
            "games" to mapOf(
                "name" to "Games",
                "apps" to listOf("com.game", 42, "com.game2"),
                "dailyLimitMinutes" to 30L,
                "mode" to "hard_block"
            ),
            "bare" to mapOf<String, Any>(),
            "broken" to "not a map",
            7 to mapOf("name" to "Numeric key")
        )
        val cats = Budgets.categoriesFromWire(raw)

        assertEquals(setOf("games", "bare"), cats.keys)
        assertEquals(
            AppCategory("Games", setOf("com.game", "com.game2"), 30, AppMode.HARD_BLOCK),
            cats["games"]
        )
        // Name defaults to the id, budget to 0 (none), mode to LIMIT.
        assertEquals(AppCategory("bare", emptySet(), 0, AppMode.LIMIT), cats["bare"])
    }

    @Test
    fun `categories survive a wire round trip`() {
        val cats = mapOf(
            "games" to AppCategory("Games", setOf("com.b", "com.a"), 45, AppMode.HARD_BLOCK),
            "social" to AppCategory("Social", emptySet(), 0, AppMode.LIMIT)
        )
        assertEquals(cats, Budgets.categoriesFromWire(Budgets.categoriesToWire(cats)))
    }

    @Test
    fun `categoriesToWire writes apps sorted and mode as its wire value`() {
        val wire = Budgets.categoriesToWire(
            mapOf("games" to AppCategory("Games", setOf("com.z", "com.a"), 20, AppMode.HARD_BLOCK))
        )
        val games = wire["games"] as Map<*, *>
        assertEquals(listOf("com.a", "com.z"), games["apps"])
        assertEquals("hard_block", games["mode"])
        assertEquals(20, games["dailyLimitMinutes"])
    }

    // ── overall cap wire format ──────────────────────────────────────────────

    @Test
    fun `capFromWire defaults to an off cap in friction only mode`() {
        assertEquals(OverallCap(), Budgets.capFromWire(null))
        assertEquals(0, OverallCap().dailyLimitMinutes)
        assertEquals(AppMode.FRICTION_ONLY, OverallCap().mode)
    }

    @Test
    fun `capFromWire treats an unknown mode as friction only`() {
        val cap = Budgets.capFromWire(mapOf("dailyLimitMinutes" to 120L, "mode" to "garbage"))
        assertEquals(120, cap.dailyLimitMinutes)
        assertEquals(AppMode.FRICTION_ONLY, cap.mode)
        assertTrue(cap.allowList.isEmpty())
    }

    @Test
    fun `cap survives a wire round trip with a sorted allow list`() {
        val cap = OverallCap(90, AppMode.HARD_BLOCK, setOf("com.maps", "com.bank"))
        val wire = Budgets.capToWire(cap)
        assertEquals(listOf("com.bank", "com.maps"), wire["allowList"])
        assertEquals(cap, Budgets.capFromWire(wire))
    }
}
