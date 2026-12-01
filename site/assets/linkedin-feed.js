(function () {
  var list = document.querySelector(".li-window ol");
  if (!list) return;

  fetch("linkedin-feed.json", { cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw new Error("feed unavailable");
      return response.json();
    })
    .then(function (feed) {
      if (!feed || !feed.posts || !feed.posts.length) return;
      var items = feed.posts.slice(0, 3);
      list.textContent = "";
      items.forEach(function (post) {
        if (!post || !post.text || !post.url || !/^https:\/\/(www\.)?linkedin\.com\//.test(post.url)) return;
        var item = document.createElement("li");
        item.className = "li-post";
        var byline = document.createElement("p");
        byline.className = "li-post__by";
        byline.appendChild(document.createTextNode("CIL Centre for Sustainable Energy "));
        var date = document.createElement("span");
        date.className = "date";
        date.textContent = post.date || "";
        byline.appendChild(date);
        var paragraph = document.createElement("p");
        var link = document.createElement("a");
        link.href = post.url;
        link.target = "_blank";
        link.rel = "noopener";
        link.appendChild(document.createTextNode(post.text));
        var note = document.createElement("span");
        note.className = "visually-hidden";
        note.textContent = " (LinkedIn, opens in a new tab)";
        link.appendChild(note);
        paragraph.appendChild(link);
        item.appendChild(byline);
        item.appendChild(paragraph);
        list.appendChild(item);
      });
    })
    .catch(function () {});
})();
