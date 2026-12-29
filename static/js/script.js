
const toast = document.getElementById("toastMessage");

function showToast(message) {
    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");

    setTimeout(() => {
        toast.classList.remove("show");
    }, 3000);
}


// LOCATION SEARCH VALIDATION

const searchForm = document.getElementById("searchForm");
const locationInput = document.getElementById("locationInput");

if (searchForm && locationInput) {
    searchForm.addEventListener("submit", function (event) {
        const area = locationInput.value.trim();

        if (!area) {
            event.preventDefault();
            showToast("Please enter your location.");
            locationInput.focus();
        }
    });
}


// CURRENT LOCATION

const locationButton = document.getElementById("locationButton");

if (locationButton) {
    locationButton.addEventListener("click", function () {

        if (!navigator.geolocation) {
            showToast("Geolocation is not supported by your browser.");
            return;
        }

        locationButton.innerHTML =
            '<i class="bi bi-hourglass-split"></i> Getting location...';

        navigator.geolocation.getCurrentPosition(
            function (position) {
                locationButton.innerHTML =
                    '<i class="bi bi-crosshair"></i> Use my current location';

                showToast(
                    "Location captured. Please select your area in the search field."
                );

                console.log("Latitude:", position.coords.latitude);
                console.log("Longitude:", position.coords.longitude);
            },

            function () {
                locationButton.innerHTML =
                    '<i class="bi bi-crosshair"></i> Use my current location';

                showToast("Unable to access your location. Please enter your area.");
            }
        );
    });
}
