;; Batch export org-mode files to RST for Sphinx.
;; Usage from repo root: emacs --batch -l docs/export.el
;; Uses vendored docs/vendor/ox-rst/ox-rst.el (no external clone required).

(let* ((docs-dir (file-name-directory load-file-name))
       (ox-dir (expand-file-name "vendor/ox-rst" docs-dir)))
  (add-to-list 'load-path ox-dir))

(require 'ox-rst)
(require 'ox-publish)

(setq user-full-name "")
(setq org-export-with-author nil)
(setq org-export-with-section-numbers nil)
(setq org-export-with-toc nil)
(setq org-export-with-sub-superscripts nil)
(setq org-export-with-timestamps nil)
(setq org-publish-timestamp-directory
      (expand-file-name ".org-timestamps/" (file-name-directory load-file-name)))
(make-directory org-publish-timestamp-directory t)

(setq org-publish-project-alist
      '(("sphinx-rst"
         :base-directory "./docs/orgmode/"
         :base-extension "org"
         :publishing-directory "./docs/source/"
         :publishing-function org-rst-publish-to-rst
         :recursive t
         :headline-levels 4
         :with-toc nil
         :with-author nil
         :section-numbers nil)
        ("sphinx-docs" :components ("sphinx-rst"))))

(org-publish "sphinx-docs" t)
