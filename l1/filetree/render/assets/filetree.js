// filetree: clicking (or Enter / Space on) a file row shows that file's card. No JS = the first card stays shown.
(function () {
  function pick(tree, row) {
    tree.querySelectorAll('.ft-file.on, .ft-card.on').forEach(function (el) { el.classList.remove('on'); });
    row.classList.add('on');
    var card = tree.querySelector('.ft-card[data-i="' + row.dataset.i + '"]');
    if (card) card.classList.add('on');
  }
  document.querySelectorAll('.filetree').forEach(function (tree) {
    tree.addEventListener('click', function (e) {
      var row = e.target.closest('.ft-file');
      if (row && tree.contains(row) && getSelection().isCollapsed) pick(tree, row);   // a drag that selects text is a comment
    });
    tree.addEventListener('keydown', function (e) {
      var row = e.target.closest && e.target.closest('.ft-file');
      if (row && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(tree, row); }
    });
  });
})();
