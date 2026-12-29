from playwright.sync_api import sync_playwright
import re


def run_naukri(config):
    jobs = []

    queries = config["queries"]
    locations = config["locations"]

    results_per_search = config.get("results_per_search", 25)

    description_cache = {}

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=config.get("headless", False)
        )

        search_page = browser.new_page()
        detail_page = browser.new_page()

        for query in queries:
            for location in locations:

                print(f"  Naukri: {query} | {location}")

                try:
                    slug_q = re.sub(
                        r"[^a-z0-9]+",
                        "-",
                        query.lower()
                    ).strip("-")

                    slug_l = re.sub(
                        r"[^a-z0-9]+",
                        "-",
                        location.lower()
                    ).strip("-")

                    # jobAge=1 = jobs posted within the last 1 day
                    url = (
                        f"https://www.naukri.com/"
                        f"{slug_q}-jobs-in-{slug_l}"
                        f"?jobAge=1"
                    )

                    response = search_page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=30000
                    )

                    if response and response.status >= 400:
                        print(f"    HTTP {response.status}")
                        continue

                    try:
                        search_page.wait_for_selector(
                            "div.srp-jobtuple-wrapper, div.cust-job-tuple, "
                            "article.jobTuple, div[class*='jobTuple'], "
                            "div[class*='cust-job-tuple']",
                            state="attached",
                            timeout=config.get("naukri_card_wait_ms", 5000),
                        )
                    except Exception:
                        # Continue to selector fallback and let it report no cards.
                        pass

                    selectors = [
                        "div.srp-jobtuple-wrapper",
                        "div.cust-job-tuple",
                        "article.jobTuple",
                        "div[class*='jobTuple']",
                        "div[class*='cust-job-tuple']"
                    ]

                    cards = []

                    for selector in selectors:

                        count = search_page.locator(
                            selector
                        ).count()

                        if count:
                            cards = search_page.locator(
                                selector
                            ).all()
                            break

                    print(f"    Search cards: {len(cards)}")

                    for card in cards[:results_per_search]:

                        def txt(selector):
                            locator = card.locator(selector)

                            if locator.count():
                                return locator.first.inner_text().strip()

                            return ""

                        title = txt("a[class*='title']")
                        company = txt("a[class*='comp-name']")

                        loc = (
                            txt("span[class*='locWdth']")
                            or location
                        )

                        exp = txt("span[class*='expwdth']")

                        # Try several possible selectors for posting age
                        posted = ""

                        posted_selectors = [
                            "span.job-post-day",
                            "span[class*='job-post-day']",
                            "span[class*='posted']",
                            "span[class*='date']",
                            ".job-post-day"
                        ]

                        for posted_selector in posted_selectors:
                            value = txt(posted_selector)

                            if value:
                                posted = value
                                break

                        link = ""

                        title_locator = card.locator(
                            "a[class*='title']"
                        )

                        if title_locator.count():
                            link = (
                                title_locator
                                .first
                                .get_attribute("href")
                                or ""
                            )

                        if not title:
                            continue

                        print(
                            f"    Job: {title}"
                            + (
                                f" | Posted: {posted}"
                                if posted
                                else ""
                            )
                        )

                        description = ""

                        if link:
                            cache_key = link.split("?", 1)[0].rstrip("/")
                            if cache_key in description_cache:
                                description = description_cache[cache_key]
                                print("      Reusing cached JD for duplicate job URL.")
                            else:
                                try:
                                    print("      Fetching JD...")
                                    detail_page.goto(
                                        link,
                                        wait_until="domcontentloaded",
                                        timeout=30000
                                    )

                                    description_selectors = [
                                        ".job-desc .dang-inner-html",
                                        ".dang-inner-html",
                                        ".job-desc",
                                        "section.job-desc",
                                        "[class*='job-desc']"
                                    ]
                                    combined_selector = ", ".join(description_selectors)
                                    try:
                                        detail_page.locator(combined_selector).first.wait_for(
                                            state="attached",
                                            timeout=config.get("naukri_description_wait_ms", 5000)
                                        )
                                    except Exception:
                                        pass

                                    for selector in description_selectors:
                                        locator = detail_page.locator(selector)
                                        if locator.count():
                                            text = locator.first.inner_text(timeout=3000).strip()
                                            if len(text) >= 50:
                                                description = text
                                                break

                                    if not description:
                                        heading = detail_page.get_by_text(
                                            "Job Description", exact=True
                                        )
                                        if heading.count():
                                            parent = heading.first.locator("..")
                                            text = parent.inner_text(timeout=3000).strip()
                                            if len(text) >= 50:
                                                description = text

                                    if description:
                                        print(f"      JD captured: {len(description)} chars")
                                    else:
                                        print("      JD not available")
                                except Exception as e:
                                    print(f"      JD fetch failed: {e}")
                                description_cache[cache_key] = description

                        jobs.append({
                            "source": "Naukri",
                            "title": title,
                            "company": company,
                            "location": loc,
                            "experience": exp,
                            "skills": "",
                            "description": description,
                            "url": link or "",
                            "posted": posted
                        })

                except Exception as e:
                    print(f"    skipped: {e}")

        browser.close()

    return jobs