import { expect, test } from "@playwright/test";

test.describe("AWAAZ Accessible UNDERSTAND End-to-End Flow", () => {
  test("translates UI across English/Hindi/Hinglish, pastes a summary, asks multilingual questions, and inspects citations", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Don't decode alone/i })).toBeVisible();

    // Switch UI to Hindi and verify visible translations + html lang
    await page.getByLabel("Select language").selectOption("hi");
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");
    await expect(page.getByRole("heading", { name: /अकेले न उलझें/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /मेरे दस्तावेज़/i })).toBeVisible();

    // Switch back to English
    await page.getByLabel("Select language").selectOption("en");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.getByRole("heading", { name: /Don't decode alone/i })).toBeVisible();

    // Toggle High Contrast & Font Size XL
    const hcButton = page.getByRole("button", { name: /High Contrast/i });
    await hcButton.click();
    await expect(hcButton).toHaveAttribute("aria-pressed", "true");
    await page.getByRole("button", { name: "A++" }).click();

    // Navigate to Documents and paste a synthetic hospital note
    await page.getByRole("link", { name: /My Documents/i }).click();
    await expect(page.getByRole("heading", { name: /My Documents/i })).toBeVisible();

    await page.getByRole("tab", { name: /Paste Text/i }).click();
    const uniqueTitle = `E2E Hospital Note ${Date.now()}`;
    await page.getByLabel("Title").fill(uniqueTitle);
    await page
      .getByLabel("Paste the text here")
      .fill(
        `CITYCARE DISCHARGE NOTE (${uniqueTitle})\nMEDICATIONS:\nTake Tab Metformin 500 mg twice daily after food.\nBILL SUMMARY:\nBalance Due: Rs. 8,500.\nFollow-up Visit: 05/12/2026 at 10:30 AM.`
      );
    await page.getByRole("button", { name: /Save & Understand/i }).click();

    await expect(page.getByRole("heading", { name: uniqueTitle })).toBeVisible();

    // Open Ask & Understand on that document
    const card = page.locator("li", { hasText: uniqueTitle });
    await card.getByRole("button", { name: /Ask & Understand/i }).click();

    await expect(page).toHaveURL(/\/understand\//);
    await expect(page.getByLabel("Active Document")).toBeVisible();

    // Ask in English
    await page
      .getByLabel(/Or Type Your Question/i)
      .fill("What medicines should I take and when is my follow-up?");
    await page.getByRole("button", { name: /Ask AWAAZ/i }).click();

    await expect(page.getByText(/Metformin 500 mg/i).first()).toBeVisible({ timeout: 15000 });

    // Expand citations
    const citBtn = page.getByRole("button", { name: /Source Citations/i }).first();
    await citBtn.click();
    await expect(citBtn).toHaveAttribute("aria-expanded", "true");
    await expect(page.getByText(/Your Document/i).first()).toBeVisible();

    // Switch language to Hindi, verify workspace UI translates, and ask Hindi quick prompt
    await page.getByLabel("Select language").selectOption("hi");
    await expect(page.getByLabel(/या अपना सवाल लिखें/i)).toBeVisible();
    await page
      .getByRole("button", { name: /मेरी दवाइयाँ कब और कैसे लेनी हैं/i })
      .click();
    await expect(page.getByText(/AWAAZ आपके दस्तावेज़ को सरल भाषा में समझाता है/i).first()).toBeVisible({
      timeout: 15000,
    });
    await expect(page.getByText(/Metformin 500 mg/i).nth(1)).toBeVisible({ timeout: 15000 });

    // Switch language to Hinglish, verify workspace UI translates, and ask follow-up
    await page.getByLabel("Select language").selectOption("hinglish");
    await page
      .getByLabel(/Ya Apna Sawaal Type Karein/i)
      .fill("Hospital bill mein kitna paisa dena hai?");
    await page.getByRole("button", { name: /AWAAZ se Poochein/i }).click();

    await expect(page.getByText(/8,500/i).first()).toBeVisible({ timeout: 15000 });
    await expect(
      page.getByText(/AWAAZ aapke document ko simple bhasha mein samjhata hai/i).first()
    ).toBeVisible({ timeout: 15000 });
  });
});
