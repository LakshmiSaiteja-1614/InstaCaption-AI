
document.addEventListener("DOMContentLoaded", () => {

    const captionForm = document.getElementById("captionForm");

    if (!captionForm) return;

    const generateBtn = document.getElementById("generateBtn");
    const loading = document.getElementById("loading");
    const result = document.getElementById("result");
    const description = document.getElementById("description");
    const tone = document.getElementById("tone");
    const count = document.getElementById("count");

    captionForm.addEventListener("submit", async (event) => {

        event.preventDefault();

        const postDescription = description.value.trim();

        if (!postDescription) {
            showMessage("Please describe your Instagram post.", "error");
            return;
        }

        if (postDescription.length > 1000) {
            showMessage("Description must be under 1000 characters.", "error");
            return;
        }

        generateBtn.disabled = true;
        generateBtn.textContent = "Generating...";
        loading.style.display = "block";
        result.innerHTML = `
            <div class="loading-animation">
                <div class="loader"></div>
                <p>Creating amazing captions for you...</p>
            </div>
        `;

        try {

            const response = await fetch("/generate", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    description: postDescription,
                    tone: tone.value,
                    count: count.value
                })
            });

            const data = await response.json();

            if (response.status === 401) {
                showMessage("Please log in again to generate captions.", "error");
                return;
            }

            if (!response.ok || !data.success) {
                throw new Error(data.message || "Caption generation failed.");
            }

            displayResults(data);

        } catch (error) {

            showMessage(error.message || "Something went wrong. Please try again.", "error");

        } finally {

            generateBtn.disabled = false;
            generateBtn.textContent = "Generate Captions ✨";
            loading.style.display = "none";
        }

    });

    function displayResults(data) {

        result.innerHTML = "";

        const heading = document.createElement("h2");
        heading.textContent = "✨ Your Generated Captions";
        result.appendChild(heading);

        data.captions.forEach((caption, index) => {

            const card = document.createElement("div");
            card.className = "caption-result-card";

            const title = document.createElement("h3");
            title.textContent = `Caption ${index + 1}`;

            const text = document.createElement("p");
            text.textContent = caption;

            const copyButton = document.createElement("button");
            copyButton.textContent = "📋 Copy Caption";

            copyButton.addEventListener("click", () => {
                copyText(caption, copyButton);
            });

            card.appendChild(title);
            card.appendChild(text);
            card.appendChild(copyButton);

            result.appendChild(card);
        });

        if (data.hashtags && data.hashtags.length > 0) {

            const hashtagCard = document.createElement("div");
            hashtagCard.className = "hashtag-result-card";

            const hashtagHeading = document.createElement("h3");
            hashtagHeading.textContent = "#️⃣ Generated Hashtags";

            const hashtagText = document.createElement("p");
            hashtagText.textContent = data.hashtags.join(" ");

            const copyHashtagsButton = document.createElement("button");
            copyHashtagsButton.textContent = "Copy All Hashtags";

            copyHashtagsButton.addEventListener("click", () => {
                copyText(data.hashtags.join(" "), copyHashtagsButton);
            });

            hashtagCard.appendChild(hashtagHeading);
            hashtagCard.appendChild(hashtagText);
            hashtagCard.appendChild(copyHashtagsButton);

            result.appendChild(hashtagCard);
        }

        const historyLink = document.createElement("a");
        historyLink.href = "/history";
        historyLink.textContent = "📚 View My Caption History";
        historyLink.className = "history-result-link";

        result.appendChild(historyLink);
    }

    async function copyText(text, button) {

        try {

            await navigator.clipboard.writeText(text);

            const originalText = button.textContent;
            button.textContent = "✓ Copied!";

            setTimeout(() => {
                button.textContent = originalText;
            }, 1500);

        } catch (error) {

            showMessage("Unable to copy. Please try again.", "error");
        }
    }

    function showMessage(message, type) {

        result.innerHTML = "";

        const messageBox = document.createElement("div");
        messageBox.className = `generator-message ${type}`;
        messageBox.textContent = message;

        result.appendChild(messageBox);
    }

});
