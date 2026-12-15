import { Locator, expect } from '@playwright/test';
import { BasePage } from './BasePage';

export class InstrumentDetailPage extends BasePage {
  async goto(umilId: string) {
    await super.goto(`/instrument/${umilId}/`);
  }

  getInstrumentName(): Locator {
    return this.page.locator('h2.notranslate').first();
  }

  getWikidataLink(): Locator {
    return this.page.locator('a[href*="wikidata.org"]');
  }

  getHBSClassification(): Locator {
    return this.page.locator(
      'tr:has-text("Hornbostel-Sachs Classification") .view-field',
    );
  }

  getLanguageTable(): Locator {
    return this.page.locator('#languageTableBody');
  }

  getLanguageTableMobile(): Locator {
    return this.page.locator('#languageTableBodyMobile');
  }

  getAddNameButton(): Locator {
    return this.page.locator('button[data-bs-target="#addNameModal"]');
  }

  getToggleLanguagesButton(): Locator {
    return this.page.locator('#toggle-language-table');
  }

  getInstrumentImage(): Locator {
    return this.page.locator('tr:has-text("Image") img');
  }

  async getLanguageNames(): Promise<string[]> {
    const isMobile = this.isMobile();
    const table = isMobile
      ? this.getLanguageTableMobile()
      : this.getLanguageTable();
    const languageCells = isMobile
      ? table.locator('.view-field')
      : table.locator('td:first-child .view-field');
    return await languageCells.allTextContents();
  }

  /**
   * One entry per language in the names table: a table row on desktop,
   * a stacked card on mobile. Each holds the label and its aliases.
   */
  private getNameEntries(): Locator {
    return this.isMobile()
      ? this.page.locator('#languageTableBodyMobile > div')
      : this.page.locator('#languageTableBody > tr');
  }

  /**
   * The names entry for a language, matched exactly so that "German"
   * doesn't also match "Swiss German" or "Low German".
   */
  private getNameEntry(language: string): Locator {
    return this.getNameEntries().filter({
      has: this.page.getByText(language, { exact: true }),
    });
  }

  /**
   * Deletes the label name of a language (the entry's Delete button)
   * and waits for the page reload that follows.
   */
  async deleteNameByLanguage(language: string) {
    await this.getNameEntry(language)
      .locator('button[data-bs-target="#deleteNameModal"]')
      .click();
    const confirmButton = this.page.locator('#confirmDeleteBtn');
    await confirmButton.waitFor({ state: 'visible' });
    await Promise.all([this.page.waitForEvent('load'), confirmButton.click()]);
  }

  /**
   * Adds a name through the "Add New Name" modal: fills the first name row,
   * publishes, confirms, and waits for the page reload that follows.
   * @param language - Wikidata language code (datalist option value), e.g. 'fr'
   */
  async addName(language: string, name: string, source = 'E2E test source') {
    // The form checks each new name against live Wikidata (WikidataService,
    // SPARQL) before publishing. Test names never exist there, so answer
    // "not found" locally instead of depending on the external service.
    await this.page.route('https://query.wikidata.org/sparql**', (route) =>
      route.fulfill({
        json: { head: { vars: ['nameLabel'] }, results: { bindings: [] } },
      }),
    );

    // Wait until Bootstrap has finished opening the modal: filling it during
    // the open transition intermittently loses typed values in WebKit.
    const modalShown = this.page.evaluate(
      () =>
        new Promise<void>((resolve) =>
          document
            .getElementById('addNameModal')!
            .addEventListener('shown.bs.modal', () => resolve(), {
              once: true,
            }),
        ),
    );
    await this.getAddNameButton().click();
    await modalShown;
    const modal = this.page.locator('#addNameModal');

    // Same wrapper classes NameRowManager renders for each name row
    const row = modal.locator('#nameRows .name-row').first();
    const fields: [Locator, string][] = [
      [row.locator('.language-input input'), language],
      [row.locator('.name-input input'), name],
      [row.locator('.source-input input'), source],
    ];
    for (const [input, value] of fields) {
      await input.fill(value);
    }
    for (const [input, value] of fields) {
      await expect(input).toHaveValue(value);
    }
    await modal.locator('button[type="submit"]').click();

    const confirmButton = this.page.locator('#confirmPublishBtn');
    await confirmButton.waitFor({ state: 'visible' });
    await Promise.all([this.page.waitForEvent('load'), confirmButton.click()]);
  }

  get1stVerificationStatus(): Locator {
    const isMobile = this.isMobile();
    if (isMobile) {
      return this.page
        .locator(
          '#languageTableBodyMobile .fw-bold:has-text("Verification Status")',
        )
        .first();
    }
    return this.page
      .locator('thead th:has-text("Verification Status")')
      .first();
  }

  get1stActions(): Locator {
    const isMobile = this.isMobile();
    const container = isMobile
      ? '#languageTableBodyMobile'
      : '#languageTableBody';
    return this.page.locator(`${container} .action-buttons`).first();
  }

  // Delete Instrument Methods
  /**
   * Gets the delete instrument button locator.
   * This button only appears for user-created instruments when authenticated.
   */
  getDeleteInstrumentButton(): Locator {
    return this.page.locator('button[data-bs-target="#deleteInstrumentModal"]');
  }

  /**
   * Gets the delete instrument confirmation modal locator.
   */
  getDeleteInstrumentModal(): Locator {
    return this.page.locator('#deleteInstrumentModal');
  }

  /**
   * Gets the confirm delete button inside the modal.
   */
  getConfirmDeleteButton(): Locator {
    return this.page.locator('#confirmDeleteInstrumentBtn');
  }

  /**
   * Gets the error container in the delete modal.
   */
  getDeleteModalError(): Locator {
    return this.page.locator('#deleteModalError');
  }

  /**
   * Gets the error message element in the delete modal.
   */
  getDeleteModalErrorMessage(): Locator {
    return this.page.locator('#deleteModalErrorMessage');
  }

  /**
   * Clicks the delete instrument button and waits for the modal to appear.
   */
  async clickDeleteInstrument(): Promise<void> {
    await this.getDeleteInstrumentButton().click();
    await this.getDeleteInstrumentModal().waitFor({ state: 'visible' });
  }

  /**
   * Confirms the deletion by clicking the confirm button in the modal.
   */
  async confirmDeleteInstrument(): Promise<void> {
    await this.getConfirmDeleteButton().click();
  }

  // Name Verification Methods
  /**
   * Checks if a name exists for a given language.
   * @param language - The language display name (e.g., "English", "French")
   * @param name - The instrument name to look for
   * @returns true if the name is visible in the table
   */
  async hasName(language: string, name: string): Promise<boolean> {
    // Matches the name as either the language's label or one of its aliases
    const entry = this.getNameEntry(language).filter({ hasText: name });
    return (await entry.count()) > 0;
  }

  /**
   * Gets the total count of instrument names displayed.
   * Handles both desktop and mobile views.
   * @returns The number of name entries displayed
   */
  async getNameCount(): Promise<number> {
    return await this.getNameEntries().count();
  }

  /**
   * Checks if the delete instrument button is visible.
   * Delete button only appears for user-created instruments when authenticated.
   * @returns true if delete button is visible
   */
  async isDeleteButtonVisible(): Promise<boolean> {
    return await this.getDeleteInstrumentButton().isVisible();
  }
}
