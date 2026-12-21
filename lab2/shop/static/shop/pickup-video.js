const pickupVideoModal = document.getElementById("pickup-video");
const pickupVideo = pickupVideoModal.querySelector("video");

pickupVideoModal.addEventListener("hidden.bs.modal", () => pickupVideo.pause());
