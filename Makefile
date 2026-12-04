.PHONY: check clean iso iso-container test verify-iso boot-test-iso

check:
	sh ./scripts/check-config.sh

test: check
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

clean:
	rm -rf .build dist

iso:
	sh ./scripts/build.sh

iso-container:
	sh ./scripts/build-container.sh

verify-iso:
	sh ./scripts/verify-iso.sh dist/LASTxOS-1-amd64.iso

boot-test-iso:
	sh ./scripts/boot-test-iso.sh dist/LASTxOS-1-amd64.iso
