const {chromium} = require("playwright-core");
const assert = require("node:assert/strict");
(async () => {
    const browser = await chromium.launch({channel:"chrome"});
    try {
        const page = await browser.newPage();
        page.setDefaultTimeout(6000);
        page.on("pageerror", console.error);
        await page.goto("http://127.0.0.1:5081");
        await page.fill("#username","tester"+Date.now());
        await page.fill("#password","testpassword");
        await page.click("button[value=register]");
        await page.fill("#title","First lesson");
        await page.fill("#content","A short lesson");
        await page.getByText("Instagram Feed Caption",{exact:true}).click();
        await page.click("#generate");
        await page.getByText("Retry",{exact:true}).click();
        await page.locator("article textarea").nth(1).waitFor();
        const first = page.locator("article textarea").first();
        assert.equal(await first.inputValue(),"Sample <b>text</b> 42");
        await first.evaluate(node => node.setSelectionRange(0,6));
        await page.getByText("Rewrite selection").first().click();
        await page.waitForFunction(()=>document.querySelector("article textarea").value.startsWith("SAMPLE"));
        await page.getByText("Restore previous").first().click();
        assert.equal(await first.inputValue(),"Sample <b>text</b> 42");
        await page.locator("article input").first().check();
        const done = page.waitForEvent("download");
        await page.click("#export");
        const md = require("fs").readFileSync(await (await done).path(),"utf8");
        assert(md.includes("LinkedIn") && !md.includes("Instagram"));
        await page.waitForFunction(()=>document.querySelector("article textarea")?.readOnly); await page.click("#create");
        await page.click("nav button");
        await page.waitForFunction(()=>document.querySelector("article textarea")?.readOnly);
        assert.equal(await page.inputValue("#content"),"A short lesson");
        await page.setViewportSize({width:375,height:800});
        assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
        console.log("Browser checks passed");
    } finally { await browser.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });
